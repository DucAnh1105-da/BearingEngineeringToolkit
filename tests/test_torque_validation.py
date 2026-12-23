import math

import pytest

from bearing_toolkit.cfd import compare_rotating_wall_torque


def test_passes_within_relative_tolerance() -> None:
    result = compare_rotating_wall_torque(2.0, 2.08, relative_error_limit_percent=5.0)
    assert result.passed
    assert result.absolute_error_nm == pytest.approx(0.08)
    assert result.relative_error_percent == pytest.approx(4.0)


def test_fails_above_relative_tolerance() -> None:
    result = compare_rotating_wall_torque(2.0, 2.12, relative_error_limit_percent=5.0)
    assert not result.passed
    assert result.relative_error_percent == pytest.approx(6.0)


def test_zero_reference_uses_absolute_tolerance() -> None:
    passed = compare_rotating_wall_torque(0.0, -5e-10, absolute_error_limit_nm=1e-9)
    failed = compare_rotating_wall_torque(0.0, 2e-9, absolute_error_limit_nm=1e-9)
    assert passed.passed and passed.relative_error_percent is None
    assert not failed.passed


def test_signed_fluent_value_is_compared_by_magnitude() -> None:
    assert compare_rotating_wall_torque(1.0, -1.0).passed


def test_absolute_tolerance_is_error_floor() -> None:
    result = compare_rotating_wall_torque(
        1e-8, 1.1e-8, relative_error_limit_percent=0.1,
        absolute_error_limit_nm=2e-9,
    )
    assert result.passed


@pytest.mark.parametrize("args", [
    (-1.0, 1.0, {}),
    (1.0, float("nan"), {}),
    (float("inf"), 1.0, {}),
    (1.0, 1.0, {"relative_error_limit_percent": -1.0}),
    (1.0, 1.0, {"absolute_error_limit_nm": -1.0}),
])
def test_rejects_invalid_inputs(args) -> None:
    analytical, simulated, kwargs = args
    with pytest.raises(ValueError):
        compare_rotating_wall_torque(analytical, simulated, **kwargs)


def test_zero_reference_serializes_without_non_finite_values() -> None:
    result = compare_rotating_wall_torque(0.0, 0.0)
    assert result.to_dict()["relative_error_percent"] is None
    assert math.isfinite(result.absolute_error_nm)
