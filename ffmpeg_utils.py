import os
import subprocess
import sys

import imageio


def _get_base_dir() -> str:
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _win_kwargs() -> dict:
    """Extra kwargs to hide console windows on Windows."""
    if os.name != 'nt':
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return {
        'startupinfo': si,
        'creationflags': subprocess.CREATE_NO_WINDOW | 0x00000008,  # DETACHED_PROCESS
    }


def get_ffmpeg_path(base_dir: str | None = None) -> str:
    if base_dir is None:
        base_dir = _get_base_dir()
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    path = os.path.join(base_dir, "ffmpeg", "bin", exe)
    if not os.path.exists(path):
        raise FileNotFoundError(f"FFmpeg not found: {path}")
    return path


def get_ffprobe_path(base_dir: str | None = None) -> str:
    if base_dir is None:
        base_dir = _get_base_dir()
    exe = "ffprobe.exe" if os.name == "nt" else "ffprobe"
    path = os.path.join(base_dir, "ffmpeg", "bin", exe)
    if not os.path.exists(path):
        raise FileNotFoundError(f"FFprobe not found: {path}")
    return path


def get_total_frames(input_file: str, ffprobe_path: str, fps: float) -> int:
    try:
        cmd = [
            ffprobe_path, "-v", "error", "-select_streams", "v:0",
            "-count_frames", "-show_entries", "stream=nb_read_frames",
            "-of", "default=noprint_wrappers=1:nokey=1", input_file,
        ]
        output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, **_win_kwargs())
        value = output.decode().strip()
        if value and value != "N/A":
            n = int(value)
            if n > 0:
                return n
        raise ValueError(f"nb_read_frames returned {value!r}")
    except Exception:
        total = 0
        reader = imageio.get_reader(input_file, 'ffmpeg')
        while True:
            try:
                reader.get_data(total)
                total += 1
            except IndexError:
                break
        reader.close()
        return total


def convert_to_standard_mp4(
    input_file: str,
    output_file: str | None = None,
    ffmpeg_path: str | None = None,
    fps: int = 30,
) -> str:
    if output_file is None:
        base, _ = os.path.splitext(input_file)
        output_file = f"{base}_converted.mp4"
    if ffmpeg_path is None:
        ffmpeg_path = get_ffmpeg_path()
    command = [
        ffmpeg_path, "-y", "-i", input_file,
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-r", str(fps), "-pix_fmt", "yuv420p", "-an", output_file,
    ]
    subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **_win_kwargs())
    if not os.path.exists(output_file):
        raise RuntimeError(f"FFmpeg failed to convert {input_file!r}")
    return output_file


def cut_video_segment(
    input_path: str,
    output_path: str,
    start_time: str,
    end_time: str,
    ffmpeg_path: str | None = None,
) -> None:
    if ffmpeg_path is None:
        ffmpeg_path = get_ffmpeg_path()
    command = [
        ffmpeg_path, "-y",
        "-ss", start_time.replace(',', '.'),
        "-to", end_time.replace(',', '.'),
        "-i", input_path,
        "-c:v", "libx264", "-preset", "fast",
        "-crf", "23", "-pix_fmt", "yuv420p",
        "-avoid_negative_ts", "make_zero",
        output_path,
    ]
    subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **_win_kwargs())
