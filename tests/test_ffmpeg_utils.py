import os

import pytest

from ffmpeg_utils import get_ffmpeg_path, get_ffprobe_path


class TestGetFfmpegPath:
    def test_raises_file_not_found_when_missing(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="FFmpeg not found"):
            get_ffmpeg_path(base_dir=str(tmp_path))

    def test_returns_correct_path_when_present(self, tmp_path):
        bin_dir = tmp_path / "ffmpeg" / "bin"
        bin_dir.mkdir(parents=True)
        exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        (bin_dir / exe).write_text("stub")

        result = get_ffmpeg_path(base_dir=str(tmp_path))

        assert result.endswith(exe)
        assert os.path.isfile(result)

    def test_error_message_contains_path(self, tmp_path):
        with pytest.raises(FileNotFoundError) as exc_info:
            get_ffmpeg_path(base_dir=str(tmp_path))
        assert str(tmp_path) in str(exc_info.value)


class TestGetFfprobePath:
    def test_raises_file_not_found_when_missing(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="FFprobe not found"):
            get_ffprobe_path(base_dir=str(tmp_path))

    def test_returns_correct_path_when_present(self, tmp_path):
        bin_dir = tmp_path / "ffmpeg" / "bin"
        bin_dir.mkdir(parents=True)
        exe = "ffprobe.exe" if os.name == "nt" else "ffprobe"
        (bin_dir / exe).write_text("stub")

        result = get_ffprobe_path(base_dir=str(tmp_path))

        assert result.endswith(exe)
        assert os.path.isfile(result)

    def test_ffmpeg_and_ffprobe_share_bin_directory(self, tmp_path):
        bin_dir = tmp_path / "ffmpeg" / "bin"
        bin_dir.mkdir(parents=True)
        ff_exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        fp_exe = "ffprobe.exe" if os.name == "nt" else "ffprobe"
        (bin_dir / ff_exe).write_text("stub")
        (bin_dir / fp_exe).write_text("stub")

        ffmpeg_dir = os.path.dirname(get_ffmpeg_path(base_dir=str(tmp_path)))
        ffprobe_dir = os.path.dirname(get_ffprobe_path(base_dir=str(tmp_path)))
        assert ffmpeg_dir == ffprobe_dir
