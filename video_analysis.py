from __future__ import annotations

from typing import Callable

import numpy as np
from PIL import Image
from scipy.fftpack import dct

HASH_SIZE = 64
IMG_SIZE = 256
MIN_LOOP_SECONDS = 1.0


def compute_phash(frame: np.ndarray, hash_size: int = 8, img_size: int = 32) -> np.ndarray:
    img = Image.fromarray(frame).convert('L').resize((img_size, img_size), Image.Resampling.LANCZOS)
    pixels = np.array(img, dtype=np.float32)
    dct_vals = dct(dct(pixels, axis=0, norm='ortho'), axis=1, norm='ortho')
    dct_low = dct_vals[:hash_size, :hash_size]
    dct_flat = dct_low.flatten()
    median_val = float(np.median(dct_flat[1:]))
    return (dct_flat > median_val).astype(np.uint8)


def hamming_distance(hash1: np.ndarray, hash2: np.ndarray) -> int:
    return int(np.count_nonzero(hash1 != hash2))


def compute_similarity(hash1: np.ndarray, hash2: np.ndarray, hash_size: int) -> float:
    dist = hamming_distance(hash1, hash2)
    return 100.0 * (hash_size ** 2 - dist) / (hash_size ** 2)


def frame_to_time(frame_number: int, fps: float) -> str:
    total_seconds = frame_number / fps
    minutes = int(total_seconds // 60)
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:06.3f}".replace('.', ',')


def compute_phashes_from_reader(
    reader,
    total_frames: int,
    hash_size: int = HASH_SIZE,
    img_size: int = IMG_SIZE,
    stop_check: Callable[[], bool] | None = None,
) -> np.ndarray:
    hashes: list[np.ndarray] = []
    for i in range(total_frames):
        if stop_check and stop_check():
            break
        hashes.append(compute_phash(reader.get_data(i), hash_size, img_size))
    return np.array(hashes) if hashes else np.empty((0, hash_size * hash_size), dtype=np.uint8)


def find_best_loop(
    phashes: np.ndarray,
    fps: float,
    hash_size: int = HASH_SIZE,
    min_loop_seconds: float = MIN_LOOP_SECONDS,
    match_threshold: float = 100.0,
    stop_check: Callable[[], bool] | None = None,
) -> dict | None:
    """
    Search for the best seamlessly looping segment in a pHash sequence.

    Returns a dict with keys start, repeat, length, similarity, command,
    or None if no loop meeting the threshold is found.
    """
    num_frames = phashes.shape[0]
    min_loop_frames = max(1, int(fps * min_loop_seconds))

    if num_frames < 2 * min_loop_frames:
        return None

    candidates: list[tuple[int, int, int, float]] = []

    for i in range(num_frames):
        if stop_check and stop_check():
            return None

        search_end = min(num_frames, i + int(fps * 10))
        for j in range(i + min_loop_frames, search_end):
            probe_len = min(num_frames - j, num_frames - i, 16)
            probe_sims = [
                compute_similarity(phashes[i + k], phashes[j + k], hash_size)
                for k in range(probe_len)
            ]
            if float(np.mean(probe_sims)) < match_threshold:
                continue

            # Extend the matching run as far as it holds
            L = probe_len
            max_L = min(num_frames - i, num_frames - j)
            while L < max_L:
                if compute_similarity(phashes[i + L], phashes[j + L], hash_size) < match_threshold:
                    break
                L += 1

            if L < min_loop_frames:
                continue

            avg_sim = sum(
                compute_similarity(phashes[i + k], phashes[j + k], hash_size)
                for k in range(L)
            ) / L

            if avg_sim >= match_threshold:
                candidates.append((i, j, L, avg_sim))
                break  # one candidate per starting frame

    if not candidates:
        return None

    # Prefer the candidate with the highest average similarity
    i, j, L, sim = max(candidates, key=lambda x: x[3])
    return {
        'start': i,
        'repeat': j,
        'length': L,
        'similarity': sim,
        'command': f"loop {frame_to_time(i, fps)} {frame_to_time(j, fps)}",
    }
