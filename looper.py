import os
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

import imageio

# Suppress console windows for all subprocess calls on Windows,
# including those spawned internally by imageio's FFmpeg backend.
if os.name == "nt":
    _orig_popen = subprocess.Popen

    def _popen_no_window(*args, **kwargs):
        kwargs.setdefault("creationflags", 0)
        kwargs["creationflags"] |= subprocess.CREATE_NO_WINDOW | 0x00000008
        if kwargs.get("startupinfo") is None:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            kwargs["startupinfo"] = si
        return _orig_popen(*args, **kwargs)

    subprocess.Popen = _popen_no_window

from ffmpeg_utils import (
    convert_to_standard_mp4,
    get_ffmpeg_path,
    get_ffprobe_path,
    get_total_frames,
)
from settings import FADE_CURVES, load_settings, save_settings
from video_analysis import (
    HASH_SIZE,
    IMG_SIZE,
    MIN_LOOP_SECONDS,
    compute_phashes_from_reader,
    find_best_loop,
)
from video_processing import apply_fade_effect

VIDEO_EXTENSIONS = ('.mp4', '.avi', '.mov', '.mkv', '.wmv')

FOLDER_LOOP = "есть LOOP"
FOLDER_NO_LOOP = "без LOOP"


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Video Loop Processor")
        self.geometry("840x700")
        self.resizable(True, True)

        self.folder_path = tk.StringVar()
        self._settings = load_settings()
        self._stop_flag = False
        self._processing_thread: threading.Thread | None = None

        self._create_widgets()
        self._apply_settings_to_ui()

    # ------------------------------------------------------------------ #
    # Widget construction                                                  #
    # ------------------------------------------------------------------ #

    def _create_widgets(self):
        folder_frame = ttk.Frame(self)
        folder_frame.pack(pady=5, padx=10, fill=tk.X)
        ttk.Label(folder_frame, text="Папка с видео:").pack(side=tk.LEFT)
        ttk.Entry(folder_frame, textvariable=self.folder_path, width=50).pack(
            side=tk.LEFT, padx=5, expand=True, fill=tk.X
        )
        ttk.Button(folder_frame, text="Обзор", command=self._browse_folder).pack(side=tk.LEFT, padx=5)

        sf = ttk.LabelFrame(self, text="Настройки")
        sf.pack(pady=5, padx=10, fill=tk.X)

        ttk.Label(sf, text="Порог совпадения (%):").grid(row=0, column=0, padx=5, pady=3, sticky=tk.W)
        self._match_threshold_var = tk.DoubleVar()
        ttk.Entry(sf, textvariable=self._match_threshold_var, width=8).grid(row=0, column=1, padx=5)

        ttk.Label(sf, text="— Видео БЕЗ лупа —").grid(
            row=1, column=0, columnspan=4, padx=5, pady=(8, 2), sticky=tk.W
        )
        ttk.Label(sf, text="Длительность fade (сек):").grid(row=2, column=0, padx=5, pady=3, sticky=tk.W)
        self._fade_duration_var = tk.DoubleVar()
        ttk.Entry(sf, textvariable=self._fade_duration_var, width=8).grid(row=2, column=1, padx=5)
        ttk.Label(sf, text="Кривая:").grid(row=2, column=2, padx=5, sticky=tk.W)
        self._fade_curve_var = tk.StringVar()
        ttk.Combobox(
            sf, textvariable=self._fade_curve_var, values=FADE_CURVES, state="readonly", width=22
        ).grid(row=2, column=3, padx=5)

        ttk.Label(sf, text="— Видео С лупом —").grid(
            row=3, column=0, columnspan=4, padx=5, pady=(8, 2), sticky=tk.W
        )
        ttk.Label(sf, text="Длительность fade (сек):").grid(row=4, column=0, padx=5, pady=3, sticky=tk.W)
        self._loop_fade_duration_var = tk.DoubleVar()
        ttk.Entry(sf, textvariable=self._loop_fade_duration_var, width=8).grid(row=4, column=1, padx=5)
        ttk.Label(sf, text="Кривая:").grid(row=4, column=2, padx=5, sticky=tk.W)
        self._loop_fade_curve_var = tk.StringVar()
        ttk.Combobox(
            sf, textvariable=self._loop_fade_curve_var, values=FADE_CURVES, state="readonly", width=22
        ).grid(row=4, column=3, padx=5)

        ttk.Button(sf, text="Сохранить настройки", command=self._save_settings).grid(
            row=5, column=3, pady=10, padx=5, sticky=tk.E
        )

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=5)
        self._start_btn = ttk.Button(
            btn_frame, text="Начать обработку", command=self._start_processing
        )
        self._start_btn.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Экспорт лога", command=self._export_log).pack(side=tk.LEFT, padx=5)

        self._progress = ttk.Progressbar(self, orient=tk.HORIZONTAL, mode='determinate')
        self._progress.pack(pady=(5, 0), padx=10, fill=tk.X)

        self._status_var = tk.StringVar(value="Готово")
        ttk.Label(self, textvariable=self._status_var, anchor=tk.W).pack(padx=12, fill=tk.X)

        self._console = scrolledtext.ScrolledText(self, height=14, state='disabled')
        self._console.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)

        out_frame = ttk.Frame(self)
        out_frame.pack(pady=5, padx=10)
        ttk.Button(
            out_frame, text=f"Открыть «{FOLDER_LOOP}»",
            command=lambda: self._open_folder(FOLDER_LOOP),
        ).pack(side=tk.LEFT, padx=5)
        ttk.Button(
            out_frame, text=f"Открыть «{FOLDER_NO_LOOP}»",
            command=lambda: self._open_folder(FOLDER_NO_LOOP),
        ).pack(side=tk.LEFT, padx=5)

    # ------------------------------------------------------------------ #
    # Settings                                                             #
    # ------------------------------------------------------------------ #

    def _apply_settings_to_ui(self):
        s = self._settings
        self._match_threshold_var.set(s["match_threshold"])
        self._fade_duration_var.set(s["fade_duration"])
        self._fade_curve_var.set(s["fade_curve"])
        self._loop_fade_duration_var.set(s["loop_fade_duration"])
        self._loop_fade_curve_var.set(s["loop_fade_curve"])

    def _read_settings_from_ui(self) -> dict:
        return {
            "match_threshold": self._match_threshold_var.get(),
            "fade_duration": self._fade_duration_var.get(),
            "fade_curve": self._fade_curve_var.get(),
            "loop_fade_duration": self._loop_fade_duration_var.get(),
            "loop_fade_curve": self._loop_fade_curve_var.get(),
        }

    def _save_settings(self):
        self._settings = self._read_settings_from_ui()
        try:
            save_settings(self._settings)
            self._log("Настройки сохранены.")
        except OSError as e:
            self._log(f"Ошибка сохранения настроек: {e}")

    # ------------------------------------------------------------------ #
    # Thread-safe GUI helpers                                              #
    # ------------------------------------------------------------------ #

    def _log(self, message: str):
        def _do():
            self._console.configure(state='normal')
            self._console.insert(tk.END, message + "\n")
            self._console.configure(state='disabled')
            self._console.see(tk.END)
        self.after(0, _do)

    def _set_status(self, text: str):
        self.after(0, lambda: self._status_var.set(text))

    def _set_progress(self, value: int, maximum: int | None = None):
        def _do():
            if maximum is not None:
                self._progress['maximum'] = maximum
            self._progress['value'] = value
        self.after(0, _do)

    def _on_processing_done(self):
        self._start_btn.config(
            text="Начать обработку", state=tk.NORMAL, command=self._start_processing
        )
        self._stop_flag = False

    # ------------------------------------------------------------------ #
    # Folder helpers                                                       #
    # ------------------------------------------------------------------ #

    def _browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_path.set(folder)
            self._log(f"Выбрана папка: {folder}")

    def _open_folder(self, folder_name: str):
        base = self.folder_path.get()
        target = os.path.join(base, folder_name)
        if not os.path.exists(target):
            self._log(f"Папка не найдена: {folder_name}")
            return
        if os.name == "nt":
            os.startfile(target)
        else:
            subprocess.Popen(["xdg-open", target])

    def _export_log(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Экспорт лога",
        )
        if not path:
            return
        content = self._console.get("1.0", tk.END)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self._log(f"Лог экспортирован: {path}")
        except OSError as e:
            self._log(f"Ошибка экспорта: {e}")

    # ------------------------------------------------------------------ #
    # Processing logic                                                     #
    # ------------------------------------------------------------------ #

    def _analyze_file(self, filepath: str) -> dict:
        """Convert, hash, and search for a loop in one video file."""
        self._log("  Конвертация для анализа...")
        ffmpeg_path = get_ffmpeg_path()
        converted = convert_to_standard_mp4(filepath, ffmpeg_path=ffmpeg_path)

        ffprobe_path = get_ffprobe_path()
        vid = imageio.get_reader(converted, 'ffmpeg')
        fps = float(vid.get_meta_data()['fps'])
        total_frames = get_total_frames(converted, ffprobe_path, fps)

        self._log(f"  Вычисляю хэши ({total_frames} кадров)...")
        phashes = compute_phashes_from_reader(
            vid, total_frames, HASH_SIZE, IMG_SIZE,
            stop_check=lambda: self._stop_flag,
        )
        vid.close()

        if self._stop_flag:
            return {'loop': None, 'fps': fps, 'converted_file': converted}

        self._log("  Ищу луп...")
        loop = find_best_loop(
            phashes, fps,
            hash_size=HASH_SIZE,
            min_loop_seconds=MIN_LOOP_SECONDS,
            match_threshold=self._settings['match_threshold'],
            stop_check=lambda: self._stop_flag,
        )

        if loop:
            self._log(
                f"  Луп найден: старт={loop['start']}, повтор={loop['repeat']}, "
                f"длина={loop['length']} кадров, совпадение={loop['similarity']:.2f}%"
            )
        else:
            self._log("  Луп не обнаружен.")

        return {'loop': loop, 'fps': fps, 'converted_file': converted}

    def _process_video(self, base_path: str, filename: str):
        if self._stop_flag:
            return
        src = os.path.join(base_path, filename)

        os.makedirs(os.path.join(base_path, FOLDER_LOOP), exist_ok=True)
        os.makedirs(os.path.join(base_path, FOLDER_NO_LOOP), exist_ok=True)

        try:
            result = self._analyze_file(src)
        except Exception as e:
            self._log(f"  Ошибка анализа: {e}")
            return

        loop = result['loop']
        converted_file = result['converted_file']

        if loop:
            dest_folder = os.path.join(base_path, FOLDER_LOOP)
            fade_duration = self._settings['loop_fade_duration']
            fade_curve = self._settings['loop_fade_curve']
            self._log("  Применяю настройки fade для видео С лупом.")
        else:
            dest_folder = os.path.join(base_path, FOLDER_NO_LOOP)
            fade_duration = self._settings['fade_duration']
            fade_curve = self._settings['fade_curve']
            self._log("  Применяю настройки fade для видео БЕЗ лупа.")

        output_path = os.path.join(dest_folder, filename)
        apply_fade_effect(
            src, output_path, fade_duration, fade_curve,
            ffprobe_path=get_ffprobe_path(),
            stop_check=lambda: self._stop_flag,
            log=self._log,
        )

        if os.path.exists(converted_file):
            try:
                os.remove(converted_file)
            except OSError:
                pass

    def _processing_task(self):
        path = self.folder_path.get()
        if not os.path.isdir(path):
            self._log("Ошибка: папка не существует.")
            self.after(0, self._on_processing_done)
            return

        # Remove leftover temp files from previous runs
        for name in os.listdir(path):
            if name.endswith("_converted.mp4"):
                try:
                    os.remove(os.path.join(path, name))
                except OSError:
                    pass

        video_files = [f for f in os.listdir(path) if f.lower().endswith(VIDEO_EXTENSIONS)]
        total = len(video_files)
        if total == 0:
            self._log("Видеофайлы не найдены.")
            self.after(0, self._on_processing_done)
            return

        self._log(f"Найдено видео: {total}")
        self._set_progress(0, total)

        for i, filename in enumerate(video_files):
            if self._stop_flag:
                self._log("Обработка остановлена.")
                break
            self._log(f"\n[{i + 1}/{total}] {filename}")
            self._set_status(f"Обрабатываю {i + 1}/{total}: {filename}")
            self._process_video(path, filename)
            self._set_progress(i + 1)

        self._log("\nОбработка завершена.")
        self._set_status("Готово")
        self.after(0, self._on_processing_done)

    # ------------------------------------------------------------------ #
    # Start / stop                                                         #
    # ------------------------------------------------------------------ #

    def _start_processing(self):
        self._save_settings()
        self._stop_flag = False
        self._start_btn.config(text="Остановить", state=tk.NORMAL, command=self._stop_processing)
        self._progress['value'] = 0
        self._console.configure(state='normal')
        self._console.delete(1.0, tk.END)
        self._console.configure(state='disabled')
        self._log("Запуск обработки...")
        self._processing_thread = threading.Thread(target=self._processing_task, daemon=True)
        self._processing_thread.start()

    def _stop_processing(self):
        self._stop_flag = True
        self._start_btn.config(state=tk.DISABLED)
        self._log("Остановка — дождитесь завершения текущей операции...")


if __name__ == "__main__":
    app = Application()
    app.mainloop()
