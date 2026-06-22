from __future__ import annotations

import math
from typing import Callable

import imageio
import numpy as np

from ffmpeg_utils import get_total_frames

CURVE_LINEAR = "Линейно"
CURVE_EXPONENTIAL = "Экспоненциально"
CURVE_QUADRATIC_BEZIER = "Квадратичная Безье"
FADE_CURVES: list[str] = [CURVE_LINEAR, CURVE_EXPONENTIAL, CURVE_QUADRATIC_BEZIER]


def compute_fade_alpha(r: float, curve_type: str) -> float:
    """Map blend position r ∈ [0, 1] to alpha ∈ [0, 1] using the given curve."""
    if curve_type == CURVE_EXPONENTIAL:
        return (math.exp(r) - 1) / (math.e - 1)
    if curve_type == CURVE_QUADRATIC_BEZIER:
        return r * r
    return r  # linear (default)


def apply_fade_effect(
    input_file: str,
    output_file: str,
    fade_duration: float,
    curve_type: str,
    ffprobe_path: str,
    stop_check: Callable[[], bool] | None = None,
    log: Callable[[str], None] | None = None,
) -> bool:
    """
    Apply a loop-back fade: trims the first `fade_duration` seconds, then
    cross-fades the tail of the remaining video back into those trimmed frames.

    Returns True on success, False if the video is too short or processing
    was interrupted via stop_check.
    """
    reader_meta = imageio.get_reader(input_file, 'ffmpeg')
    meta = reader_meta.get_meta_data()
    fps = float(meta.get('fps', 25))
    reader_meta.close()

    fade_frames = int(fps * fade_duration)
    total_frames = get_total_frames(input_file, ffprobe_path, fps)

    if total_frames < fade_frames * 2:
        if log:
            log("Видео слишком короткое для применения эффекта fade.")
        return False

    if log:
        log(
            f"Применяю fade: fade_frames={fade_frames}, "
            f"всего кадров={total_frames}, кривая={curve_type}"
        )

    # Read the leading frames that will be used as the cross-fade overlay
    reader_overlay = imageio.get_reader(input_file, 'ffmpeg')
    overlay_frames: list[np.ndarray] = []
    for i in range(fade_frames):
        try:
            overlay_frames.append(reader_overlay.get_data(i))
        except IndexError:
            break
    reader_overlay.close()

    new_total = total_frames - fade_frames
    fade_start = new_total - fade_frames

    reader = imageio.get_reader(input_file, 'ffmpeg')
    writer = imageio.get_writer(output_file, fps=fps)
    try:
        for new_idx in range(new_total):
            if stop_check and stop_check():
                return False
            try:
                frame = reader.get_data(new_idx + fade_frames)
            except IndexError:
                break

            if new_idx < fade_start:
                writer.append_data(frame)
            else:
                ov_idx = min(new_idx - fade_start, len(overlay_frames) - 1)
                # r reaches 1.0 at the last overlay frame for a complete blend
                r = (ov_idx + 1) / fade_frames
                alpha = compute_fade_alpha(r, curve_type)
                blended = (
                    (1 - alpha) * frame.astype(np.float32)
                    + alpha * overlay_frames[ov_idx].astype(np.float32)
                )
                writer.append_data(np.clip(blended, 0, 255).astype(np.uint8))
    finally:
        writer.close()
        reader.close()

    if log:
        log(f"Fade применён, сохранено в {output_file}")
    return True
