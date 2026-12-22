import pytest

from bearing_toolkit.core.bearing import BearingGeometry


@pytest.fixture
def valid_bearing() -> BearingGeometry:
    # Synthetic test fixture only; not manufacturer catalog data.
    return BearingGeometry(
        "TEST-BEARING",
        "deep_groove_ball",
        0.025,
        0.052,
        0.015,
        0.0385,
        0.007,
        9,
    )


def test_valid_geometry_is_stored_in_si(valid_bearing: BearingGeometry) -> None:
    assert valid_bearing.bore_diameter_m == pytest.approx(0.025)
    assert valid_bearing.rolling_element_count == 9


@pytest.mark.parametrize(
    "field,value",
    [
        ("bore_diameter_m", 0.0),
        ("outside_diameter_m", -0.05),
        ("width_m", float("inf")),
        ("pitch_diameter_m", float("nan")),
        ("rolling_element_diameter_m", 0.0),
    ],
)
def test_invalid_dimensions_are_rejected(
    valid_bearing: BearingGeometry, field: str, value: float
) -> None:
    values = {
        name: getattr(valid_bearing, name)
        for name in valid_bearing.__dataclass_fields__
    }
    values[field] = value
    with pytest.raises(ValueError):
        BearingGeometry(**values)


def test_inconsistent_diameter_order_is_rejected() -> None:
    with pytest.raises(ValueError, match="bore < pitch"):
        BearingGeometry(
            "INVALID",
            "deep_groove_ball",
            0.04,
            0.052,
            0.015,
            0.038,
            0.007,
            9,
        )


def test_invalid_element_count_is_rejected(valid_bearing: BearingGeometry) -> None:
    values = {
        name: getattr(valid_bearing, name)
        for name in valid_bearing.__dataclass_fields__
    }
    values["rolling_element_count"] = 2
    with pytest.raises(ValueError):
        BearingGeometry(**values)


def test_boolean_element_count_is_rejected(valid_bearing: BearingGeometry) -> None:
    values = {
        name: getattr(valid_bearing, name)
        for name in valid_bearing.__dataclass_fields__
    }
    values["rolling_element_count"] = True
    with pytest.raises(TypeError):
        BearingGeometry(**values)


def test_invalid_contact_angle_is_rejected(valid_bearing: BearingGeometry) -> None:
    values = {
        name: getattr(valid_bearing, name)
        for name in valid_bearing.__dataclass_fields__
    }
    values["contact_angle_deg"] = 90.0
    with pytest.raises(ValueError):
        BearingGeometry(**values)


def test_boolean_dimension_is_rejected() -> None:
    with pytest.raises(ValueError):
        BearingGeometry(
            "INVALID", "deep_groove_ball", True, 0.052, 0.015, 0.038, 0.007, 9
        )


def test_boolean_contact_angle_is_rejected() -> None:
    with pytest.raises(ValueError):
        BearingGeometry(
            "INVALID",
            "deep_groove_ball",
            0.025,
            0.052,
            0.015,
            0.038,
            0.007,
            9,
            True,
        )
