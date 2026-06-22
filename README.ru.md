# Video Loop Processor

> [🇬🇧 English](README.md) | 🇷🇺 Русский

Десктопное GUI-приложение для автоматического обнаружения зацикленных сегментов в видеофайлах и наложения плавного cross-fade эффекта для подготовки к бесшовному зацикленному воспроизведению.

## Возможности

- Обнаружение лупа с помощью перцептивного хэширования (pHash на основе ДКП)
- Настраиваемый порог совпадения для регулировки чувствительности
- Три типа кривой fade: линейная, экспоненциальная, квадратичная Безье
- Независимые настройки fade для видео с лупом и без
- Поддержка форматов MP4, AVI, MOV, MKV, WMV
- Сортировка результатов по папкам `есть LOOP` и `без LOOP`
- Настройки сохраняются между сессиями в `settings.json`
- Прокручиваемый лог с кнопкой экспорта в файл
- Сборка в единый портативный EXE через PyInstaller

## Технологический стек

| Компонент | Технология |
|---|---|
| Интерфейс | Python 3, tkinter / ttk |
| Анализ лупа | pHash (ДКП), SciPy, NumPy, Pillow |
| Чтение видео | imageio (бэкенд FFmpeg) |
| Кодирование | FFmpeg |
| Тесты | pytest |

## Требования

- Python 3.10+
- FFmpeg расположен по пути `ffmpeg/bin/ffmpeg[.exe]` относительно скрипта
- pip

## Установка

```bash
# Клонировать репозиторий
git clone <repository-url>
cd video-loop-processor

# Создать и активировать виртуальное окружение
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
.venv\Scripts\activate      # Windows

# Установить зависимости
pip install -r requirements.txt
```

> FFmpeg **не включён** в репозиторий. Скачайте сборку на [ffmpeg.org](https://ffmpeg.org/download.html)
> и поместите `ffmpeg.exe` и `ffprobe.exe` в папку `ffmpeg/bin/`.

## Запуск

```bash
python looper.py
```

## Сборка портативного EXE

Перед сборкой бинарные файлы FFmpeg должны находиться в `ffmpeg/bin/`.

```bash
build.bat          # Windows
```

Или вручную:

```bash
pyinstaller looper.py --onefile --windowed --noconsole
```

Готовый `dist/looper.exe` будет искать `ffmpeg/bin/` рядом с собой.

## Запуск тестов

```bash
pytest tests/
```

## Структура проекта

```
video-loop-processor/
├── looper.py              # Точка входа и GUI-приложение
├── video_analysis.py      # Вычисление pHash и поиск лупа
├── video_processing.py    # Логика наложения эффекта fade
├── ffmpeg_utils.py        # Вспомогательные функции FFmpeg / FFprobe
├── settings.py            # Загрузка и сохранение настроек
├── requirements.txt       # Зависимости Python
├── build.bat              # Скрипт сборки PyInstaller (Windows)
├── tests/
│   ├── test_video_analysis.py
│   ├── test_video_processing.py
│   ├── test_ffmpeg_utils.py
│   └── test_settings.py
└── ffmpeg/
    └── bin/
        ├── ffmpeg.exe
        └── ffprobe.exe
```

## Лицензия

[MIT](LICENSE)
