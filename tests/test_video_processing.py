import math

import pytest

from video_processing import (
    CURVE_EXPONENTIAL,
    CURVE_LINEAR,
    CURVE_QUADRATIC_BEZIER,
    compute_fade_alpha,
)


class TestComputeFadeAlpha:
    # --- linear ---

    def test_linear_zero(self):
        assert compute_fade_alpha(0.0, CURVE_LINEAR) == pytest.approx(0.0)

    def test_linear_one(self):
        assert compute_fade_alpha(1.0, CURVE_LINEAR) == pytest.approx(1.0)

    def test_linear_midpoint(self):
        assert compute_fade_alpha(0.5, CURVE_LINEAR) == pytest.approx(0.5)

    def test_linear_is_identity(self):
        for r in (0.0, 0.25, 0.5, 0.75, 1.0):
            assert compute_fade_alpha(r, CURVE_LINEAR) == pytest.approx(r)

    # --- exponential ---

    def test_exponential_zero(self):
        assert compute_fade_alpha(0.0, CURVE_EXPONENTIAL) == pytest.approx(0.0)

    def test_exponential_one(self):
        assert compute_fade_alpha(1.0, CURVE_EXPONENTIAL) == pytest.approx(1.0)

    def test_exponential_midpoint_below_half(self):
        # Convex curve: starts slow, ends fast → midpoint < 0.5
        assert compute_fade_alpha(0.5, CURVE_EXPONENTIAL) < 0.5

    def test_exponential_formula(self):
        r = 0.3
        expected = (math.exp(r) - 1) / (math.e - 1)
        assert compute_fade_alpha(r, CURVE_EXPONENTIAL) == pytest.approx(expected)

    # --- quadratic bezier ---

    def test_quadratic_zero(self):
        assert compute_fade_alpha(0.0, CURVE_QUADRATIC_BEZIER) == pytest.approx(0.0)

    def test_quadratic_one(self):
        assert compute_fade_alpha(1.0, CURVE_QUADRATIC_BEZIER) == pytest.approx(1.0)

    def test_quadratic_midpoint(self):
        assert compute_fade_alpha(0.5, CURVE_QUADRATIC_BEZIER) == pytest.approx(0.25)

    def test_quadratic_is_r_squared(self):
        for r in (0.1, 0.4, 0.7, 0.9):
            assert compute_fade_alpha(r, CURVE_QUADRATIC_BEZIER) == pytest.approx(r * r)

    # --- unknown curve falls back to linear ---

    def test_unknown_curve_defaults_to_linear(self):
        assert compute_fade_alpha(0.6, "НеизвестнаяКривая") == pytest.approx(0.6)

    def test_empty_curve_name_defaults_to_linear(self):
        assert compute_fade_alpha(0.3, "") == pytest.approx(0.3)

    # --- monotonicity ---

    def test_all_curves_are_monotone(self):
        curves = [CURVE_LINEAR, CURVE_EXPONENTIAL, CURVE_QUADRATIC_BEZIER]
        rs = [i / 10 for i in range(11)]
        for curve in curves:
            values = [compute_fade_alpha(r, curve) for r in rs]
            for a, b in zip(values, values[1:]):
                assert a <= b + 1e-9, f"{curve} is not monotone near {a:.3f} → {b:.3f}"
