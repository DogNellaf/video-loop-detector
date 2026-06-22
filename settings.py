import json
import os
import sys

DEFAULT_SETTINGS: dict = {
    "match_threshold": 100.0,
    "fade_duration": 5.0,
    "fade_curve": "Линейно",
    "loop_fade_duration": 5.0,
    "loop_fade_curve": "Линейно",
}

FADE_CURVES: list[str] = ["Линейно", "Экспоненциально", "Квадратичная Безье"]


def get_config_path() -> str:
    if getattr(sys, 'frozen', False):
        return os.path.join(os.path.dirname(sys.executable), "settings.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")


def load_settings(config_path: str | None = None) -> dict:
    if config_path is None:
        config_path = get_config_path()
    if not os.path.exists(config_path):
        return dict(DEFAULT_SETTINGS)
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        result = dict(DEFAULT_SETTINGS)
        result.update({k: data[k] for k in DEFAULT_SETTINGS if k in data})
        return result
    except (json.JSONDecodeError, OSError, ValueError):
        return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict, config_path: str | None = None) -> None:
    if config_path is None:
        config_path = get_config_path()
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=4)
