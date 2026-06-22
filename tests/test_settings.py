import json

import pytest

from settings import DEFAULT_SETTINGS, load_settings, save_settings


class TestLoadSettings:
    def test_returns_defaults_when_file_missing(self, tmp_path):
        path = str(tmp_path / "settings.json")
        result = load_settings(path)
        assert result == DEFAULT_SETTINGS

    def test_loads_all_keys_from_file(self, tmp_path):
        path = str(tmp_path / "settings.json")
        data = {
            "match_threshold": 95.0,
            "fade_duration": 3.0,
            "fade_curve": "Экспоненциально",
            "loop_fade_duration": 4.5,
            "loop_fade_curve": "Квадратичная Безье",
        }
        with open(path, "w") as f:
            json.dump(data, f)

        result = load_settings(path)

        assert result["match_threshold"] == 95.0
        assert result["fade_duration"] == 3.0
        assert result["fade_curve"] == "Экспоненциально"
        assert result["loop_fade_duration"] == 4.5
        assert result["loop_fade_curve"] == "Квадратичная Безье"

    def test_partial_file_fills_missing_keys_with_defaults(self, tmp_path):
        path = str(tmp_path / "settings.json")
        with open(path, "w") as f:
            json.dump({"match_threshold": 90.0}, f)

        result = load_settings(path)

        assert result["match_threshold"] == 90.0
        assert result["fade_duration"] == DEFAULT_SETTINGS["fade_duration"]
        assert result["fade_curve"] == DEFAULT_SETTINGS["fade_curve"]

    def test_invalid_json_returns_defaults(self, tmp_path):
        path = str(tmp_path / "settings.json")
        with open(path, "w") as f:
            f.write("not { valid json [[[")

        result = load_settings(path)
        assert result == DEFAULT_SETTINGS

    def test_extra_keys_in_file_are_ignored(self, tmp_path):
        path = str(tmp_path / "settings.json")
        data = dict(DEFAULT_SETTINGS)
        data["unknown_key"] = "some_value"
        with open(path, "w") as f:
            json.dump(data, f)

        result = load_settings(path)
        assert "unknown_key" not in result

    def test_returns_independent_copy_of_defaults(self, tmp_path):
        path = str(tmp_path / "nonexistent_settings.json")
        result = load_settings(path)
        result["match_threshold"] = 0.0
        assert DEFAULT_SETTINGS["match_threshold"] != 0.0


class TestSaveSettings:
    def test_roundtrip_preserves_all_values(self, tmp_path):
        path = str(tmp_path / "settings.json")
        original = dict(DEFAULT_SETTINGS)
        original["match_threshold"] = 88.0
        original["fade_curve"] = "Экспоненциально"

        save_settings(original, path)
        result = load_settings(path)

        assert result == original

    def test_creates_valid_json_file(self, tmp_path):
        path = str(tmp_path / "settings.json")
        save_settings(dict(DEFAULT_SETTINGS), path)

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert isinstance(data, dict)
        assert "match_threshold" in data

    def test_overwrites_existing_file(self, tmp_path):
        path = str(tmp_path / "settings.json")
        save_settings({**DEFAULT_SETTINGS, "match_threshold": 80.0}, path)
        save_settings({**DEFAULT_SETTINGS, "match_threshold": 95.0}, path)

        result = load_settings(path)
        assert result["match_threshold"] == 95.0

    def test_uses_utf8_encoding(self, tmp_path):
        path = str(tmp_path / "settings.json")
        data = dict(DEFAULT_SETTINGS)
        data["fade_curve"] = "Квадратичная Безье"
        save_settings(data, path)

        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        assert "Квадратичная" in raw
