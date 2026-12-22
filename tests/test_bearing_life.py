import pytest

from bearing_toolkit.calculations.bearing_life import calculate_basic_rating_life


def test_ball_bearing_basic_rating_life() -> None:
    result = calculate_basic_rating_life(20_000.0, 5_000.0, 1_800.0, "ball")
    assert result.life_exponent == 3.0
    assert result.life_million_revolutions == pytest.approx(64.0)
    assert result.life_hours == pytest.approx(592.5925926)


def test_roller_bearing_uses_ten_thirds_exponent() -> None:
    result = calculate_basic_rating_life(20_000.0, 5_000.0, 1_800.0, "roller")
    assert result.life_exponent == pytest.approx(10.0 / 3.0)
    assert result.life_million_revolutions == pytest.approx(4.0 ** (10.0 / 3.0))


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf"), True])
def test_invalid_life_inputs_are_rejected(value: float) -> None:
    with pytest.raises(ValueError):
        calculate_basic_rating_life(value, 1000.0, 1800.0)


def test_invalid_bearing_type_is_rejected() -> None:
    with pytest.raises(ValueError):
        calculate_basic_rating_life(20_000.0, 5_000.0, 1800.0, "hybrid")
