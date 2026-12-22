import math

import pytest

from bearing_toolkit.calculations.load_distribution import (
    calculate_radial_load_distribution,
)
from bearing_toolkit.core.bearing import BearingGeometry


@pytest.fixture
def bearing() -> BearingGeometry:
    return BearingGeometry(
        "SYNTHETIC-8-ELEMENT",
        "deep_groove_ball",
        0.025,
        0.052,
        0.015,
        0.0385,
        0.007,
        8,
    )


def test_radial_equilibrium_is_reconstructed(bearing: BearingGeometry) -> None:
    result = calculate_radial_load_distribution(bearing, 1200.0)
    assert result.reconstructed_radial_load_n == pytest.approx(1200.0)
    assert result.applied_radial_load_n == pytest.approx(1200.0)


def test_loads_are_non_negative_and_maximum_is_reported(
    bearing: BearingGeometry,
) -> None:
    result = calculate_radial_load_distribution(bearing, 1200.0)
    loads = [element.normal_load_n for element in result.element_loads]
    assert all(load >= 0.0 for load in loads)
    assert result.maximum_element_load_n == pytest.approx(max(loads))


def test_load_distribution_rotates_with_load_direction(
    bearing: BearingGeometry,
) -> None:
    first = calculate_radial_load_distribution(bearing, 1000.0, 0.0)
    rotated = calculate_radial_load_distribution(bearing, 1000.0, 45.0)
    assert first.maximum_element_load_n != pytest.approx(
        rotated.maximum_element_load_n
    )
    assert rotated.reconstructed_radial_load_n == pytest.approx(1000.0)


def test_non_loaded_elements_have_zero_load(bearing: BearingGeometry) -> None:
    result = calculate_radial_load_distribution(bearing, 1000.0)
    assert any(element.normal_load_n == 0.0 for element in result.element_loads)


def test_nonzero_contact_angle_is_not_supported() -> None:
    angled = BearingGeometry(
        "ANGULAR",
        "angular_contact_ball",
        0.025,
        0.052,
        0.015,
        0.0385,
        0.007,
        9,
        15.0,
    )
    with pytest.raises(ValueError, match="zero contact angle"):
        calculate_radial_load_distribution(angled, 500.0)


@pytest.mark.parametrize("load", [0.0, -1.0, float("nan"), float("inf"), True])
def test_invalid_radial_load_is_rejected(bearing: BearingGeometry, load: float) -> None:
    with pytest.raises(ValueError):
        calculate_radial_load_distribution(bearing, load)


def test_result_contains_one_entry_per_rolling_element(
    bearing: BearingGeometry,
) -> None:
    result = calculate_radial_load_distribution(bearing, 500.0)
    assert len(result.element_loads) == bearing.rolling_element_count
    assert [item.element_index for item in result.element_loads] == list(range(8))
