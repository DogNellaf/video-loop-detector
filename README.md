# Video Loop Processor

> 🇬🇧 English | [🇷🇺 Русский](README.ru.md)

A desktop GUI application that automatically detects seamlessly looping segments in video files and applies smooth cross-fade effects to prepare them for seamless looped playback.

## Features

- Loop detection using perceptual hashing (pHash with DCT)
- Configurable match threshold for fine-tuning detection sensitivity
- Three fade curve types: Linear, Exponential, Quadratic Bézier
- Independent fade settings for videos with and without a detected loop
- Supports MP4, AVI, MOV, MKV, and WMV formats
- Results sorted into `есть LOOP` and `без LOOP` output folders
- Settings persisted across sessions in `settings.json`
- Scrollable console log with one-click export to file
- Builds into a single portable executable via PyInstaller

## Tech Stack

| Component | Technology |
|---|---|
| GUI | Python 3, tkinter / ttk |
| Loop detection | pHash (DCT), SciPy, NumPy, Pillow |
| Video I/O | imageio (FFmpeg backend) |
| Video encoding | FFmpeg |
| Tests | pytest |

## Requirements

- Python 3.10+
- FFmpeg placed at `ffmpeg/bin/ffmpeg[.exe]` relative to the script
- pip

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd video-loop-processor

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
.venv\Scripts\activate      # Windows

# Install dependencies
pip install -r requirements.txt
```

> FFmpeg is **not** included. Download a build from [ffmpeg.org](https://ffmpeg.org/download.html)
> and place `ffmpeg.exe` and `ffprobe.exe` in `ffmpeg/bin/`.

## Running

```bash
python looper.py
```

## Building a Portable Executable

FFmpeg binaries must already be present in `ffmpeg/bin/` before building.

```bash
build.bat          # Windows
```

Or manually:

```bash
pyinstaller looper.py --onefile --windowed --noconsole
```

The resulting `dist/looper.exe` will look for `ffmpeg/bin/` next to itself.

## Running Tests

```bash
pytest tests/
```

## Project Structure

```
video-loop-processor/
├── looper.py              # Entry point and GUI application
├── video_analysis.py      # Perceptual hash computation and loop detection
├── video_processing.py    # Fade effect blending logic
├── ffmpeg_utils.py        # FFmpeg / FFprobe helpers
├── settings.py            # Settings load and save
├── requirements.txt       # Python dependencies
├── build.bat              # PyInstaller build script (Windows)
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

## License

[MIT](LICENSE)
