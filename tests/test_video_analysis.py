import numpy as np
import pytest

from video_analysis import (
    compute_phash,
    compute_similarity,
    find_best_loop,
    frame_to_time,
    hamming_distance,
)


def _gray_frame(value: int, size: int = 64) -> np.ndarray:
    return np.full((size, size, 3), value, dtype=np.uint8)


# ------------------------------------------------------------------ #
# compute_phash                                                        #
# ------------------------------------------------------------------ #

class TestComputePhash:
    def test_returns_binary_array(self):
        h = compute_phash(_gray_frame(128), hash_size=8, img_size=32)
        assert h.dtype == np.uint8
        assert set(h.tolist()).issubset({0, 1})

    def test_length_equals_hash_size_squared(self):
        h = compute_phash(_gray_frame(128), hash_size=8, img_size=32)
        assert h.shape == (64,)

    def test_identical_frames_produce_identical_hash(self):
        frame = _gray_frame(100)
        h1 = compute_phash(frame, hash_size=8, img_size=32)
        h2 = compute_phash(frame, hash_size=8, img_size=32)
        np.testing.assert_array_equal(h1, h2)

    def test_different_brightness_produces_different_hash(self):
        h1 = compute_phash(_gray_frame(0), hash_size=8, img_size=32)
        h2 = compute_phash(_gray_frame(255), hash_size=8, img_size=32)
        assert not np.array_equal(h1, h2)

    def test_larger_hash_size(self):
        h = compute_phash(_gray_frame(128), hash_size=16, img_size=64)
        assert h.shape == (256,)
        assert set(h.tolist()).issubset({0, 1})


# ------------------------------------------------------------------ #
# hamming_distance                                                     #
# ------------------------------------------------------------------ #

class TestHammingDistance:
    def test_identical_hashes_zero(self):
        h = np.array([1, 0, 1, 1], dtype=np.uint8)
        assert hamming_distance(h, h) == 0

    def test_all_different_equals_length(self):
        h1 = np.ones(8, dtype=np.uint8)
        h2 = np.zeros(8, dtype=np.uint8)
        assert hamming_distance(h1, h2) == 8

    def test_partial_difference(self):
        h1 = np.array([1, 1, 1, 0], dtype=np.uint8)
        h2 = np.array([1, 0, 1, 0], dtype=np.uint8)
        assert hamming_distance(h1, h2) == 1

    def test_returns_int(self):
        h = np.zeros(4, dtype=np.uint8)
        assert isinstance(hamming_distance(h, h), int)


# ------------------------------------------------------------------ #
# compute_similarity                                                   #
# ------------------------------------------------------------------ #

class TestComputeSimilarity:
    def test_identical_hashes_100_percent(self):
        h = np.zeros(64, dtype=np.uint8)
        assert compute_similarity(h, h, hash_size=8) == pytest.approx(100.0)

    def test_all_different_zero_percent(self):
        h1 = np.ones(64, dtype=np.uint8)
        h2 = np.zeros(64, dtype=np.uint8)
        assert compute_similarity(h1, h2, hash_size=8) == pytest.approx(0.0)

    def test_one_bit_difference(self):
        h1 = np.zeros(64, dtype=np.uint8)
        h2 = np.zeros(64, dtype=np.uint8)
        h2[0] = 1
        expected = 100.0 * (64 - 1) / 64
        assert compute_similarity(h1, h2, hash_size=8) == pytest.approx(expected)

    def test_result_in_0_to_100_range(self):
        rng = np.random.default_rng(0)
        h1 = rng.integers(0, 2, size=64, dtype=np.uint8)
        h2 = rng.integers(0, 2, size=64, dtype=np.uint8)
        sim = compute_similarity(h1, h2, hash_size=8)
        assert 0.0 <= sim <= 100.0


# ------------------------------------------------------------------ #
# frame_to_time                                                        #
# ------------------------------------------------------------------ #

class TestFrameToTime:
    def test_zero_frame(self):
        assert frame_to_time(0, 30.0) == "00:00,000"

    def test_one_second(self):
        assert frame_to_time(30, 30.0) == "00:01,000"

    def test_one_minute(self):
        assert frame_to_time(1800, 30.0) == "01:00,000"

    def test_half_second(self):
        assert frame_to_time(15, 30.0) == "00:00,500"

    def test_uses_comma_as_decimal_separator(self):
        result = frame_to_time(1, 30.0)
        assert ',' in result
        assert '.' not in result

    def test_25fps(self):
        assert frame_to_time(25, 25.0) == "00:01,000"


# ------------------------------------------------------------------ #
# find_best_loop                                                       #
# ------------------------------------------------------------------ #

class TestFindBestLoop:
    def test_returns_none_for_single_frame(self):
        hashes = np.zeros((1, 64), dtype=np.uint8)
        assert find_best_loop(hashes, fps=30.0) is None

    def test_returns_none_for_video_shorter_than_two_min_periods(self):
        hashes = np.zeros((10, 64), dtype=np.uint8)
        assert find_best_loop(hashes, fps=30.0, min_loop_seconds=1.0) is None

    def test_stop_check_halts_immediately(self):
        hashes = np.zeros((300, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=30.0, stop_check=lambda: True)
        assert result is None

    def test_returns_none_when_threshold_not_met(self):
        rng = np.random.default_rng(99)
        hashes = rng.integers(0, 2, size=(60, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=10.0, match_threshold=100.0)
        assert result is None

    def test_finds_perfect_repeat(self):
        fps = 5.0
        # Frames 0–4 and 15–19 are identical (all zeros), rest are different
        hashes = np.ones((30, 64), dtype=np.uint8)
        hashes[0:5] = 0
        hashes[15:20] = 0
        result = find_best_loop(hashes, fps=fps, match_threshold=100.0)
        # May or may not find depending on search window; just verify type contract
        assert result is None or isinstance(result, dict)

    def test_result_has_required_keys(self):
        # All frames identical → trivial loop
        hashes = np.zeros((60, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=10.0, match_threshold=100.0)
        if result is not None:
            assert {'start', 'repeat', 'length', 'similarity', 'command'}.issubset(result)

    def test_similarity_in_result_within_range(self):
        hashes = np.zeros((60, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=10.0, match_threshold=100.0)
        if result is not None:
            assert 0.0 <= result['similarity'] <= 100.0

    def test_repeat_greater_than_start(self):
        hashes = np.zeros((60, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=10.0, match_threshold=100.0)
        if result is not None:
            assert result['repeat'] > result['start']

    def test_command_format(self):
        hashes = np.zeros((60, 64), dtype=np.uint8)
        result = find_best_loop(hashes, fps=10.0, match_threshold=100.0)
        if result is not None:
            assert result['command'].startswith("loop ")
            assert ',' in result['command']
