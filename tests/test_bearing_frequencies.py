import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.dynamics.frequencies import calculate_bearing_frequencies


@pytest.fixture
def bearing() -> BearingGeometry:
    return BearingGeometry(
        "SYNTHETIC-BALL-BEARING",
        "deep_groove_ball",
        0.025,
        0.052,
        0.015,
        0.0385,
        0.007,
        9,
        0.0,
    )


def test_characteristic_frequencies_match_kinematic_reference(
    bearing: BearingGeometry,
) -> None:
    result = calculate_bearing_frequencies(bearing, 1800.0)
    assert result.shaft_frequency_hz == pytest.approx(30.0)
    assert result.fundamental_train_frequency_hz == pytest.approx(12.27272727)
    assert result.ball_pass_frequency_outer_hz == pytest.approx(110.45454545)
    assert result.ball_pass_frequency_inner_hz == pytest.approx(159.54545455)
    assert result.ball_spin_frequency_hz == pytest.approx(79.77272727)


def test_inner_and_outer_pass_frequency_relationship(
    bearing: BearingGeometry,
) -> None:
    result = calculate_bearing_frequencies(bearing, 1500.0)
    assert result.ball_pass_frequency_inner_hz > result.ball_pass_frequency_outer_hz


def test_characteristic_frequencies_scale_linearly_with_speed(
    bearing: BearingGeometry,
) -> None:
    first = calculate_bearing_frequencies(bearing, 1000.0)
    second = calculate_bearing_frequencies(bearing, 2000.0)
    assert second.ball_pass_frequency_outer_hz == pytest.approx(
        2.0 * first.ball_pass_frequency_outer_hz
    )
    assert second.ball_spin_frequency_hz == pytest.approx(
        2.0 * first.ball_spin_frequency_hz
    )


def test_roller_bearing_is_not_supported() -> None:
    roller = BearingGeometry(
        "SYNTHETIC-ROLLER",
        "cylindrical_roller",
        0.025,
        0.052,
        0.015,
        0.0385,
        0.007,
        9,
    )
    with pytest.raises(ValueError, match="ball bearings"):
        calculate_bearing_frequencies(roller, 1800.0)


@pytest.mark.parametrize("speed", [0.0, -1.0, float("nan"), float("inf"), True])
def test_invalid_shaft_speed_is_rejected(
    bearing: BearingGeometry,
    speed: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_bearing_frequencies(bearing, speed)
