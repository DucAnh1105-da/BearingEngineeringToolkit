import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry.bearing_assembly import build_simplified_bearing_layout


@pytest.fixture
def bearing() -> BearingGeometry:
    return BearingGeometry(
        "SYNTHETIC-BEARING",
        "deep_groove_ball",
        0.020,
        0.050,
        0.014,
        0.035,
        0.006,
        8,
    )


def test_layout_has_one_ball_center_per_rolling_element(
    bearing: BearingGeometry,
) -> None:
    layout = build_simplified_bearing_layout(bearing)
    assert len(layout.ball_centers_m) == bearing.rolling_element_count


def test_ring_surfaces_are_tangent_to_ball_pitch_circle(
    bearing: BearingGeometry,
) -> None:
    layout = build_simplified_bearing_layout(bearing)
    assert layout.inner_ring_outer_radius_m + layout.ball_radius_m == pytest.approx(
        layout.pitch_radius_m
    )
    assert layout.outer_ring_inner_radius_m - layout.ball_radius_m == pytest.approx(
        layout.pitch_radius_m
    )


def test_ball_centers_lie_on_pitch_circle_and_midplane(
    bearing: BearingGeometry,
) -> None:
    layout = build_simplified_bearing_layout(bearing)
    for x, y, z in layout.ball_centers_m:
        assert (x**2 + y**2) ** 0.5 == pytest.approx(layout.pitch_radius_m)
        assert z == pytest.approx(bearing.width_m / 2.0)


def test_impossible_inner_ring_stack_is_rejected() -> None:
    bearing = BearingGeometry(
        "TOO-LARGE-BORE", "deep_groove_ball", 0.034, 0.050, 0.014, 0.035, 0.006, 8
    )
    with pytest.raises(ValueError, match="inner ring"):
        build_simplified_bearing_layout(bearing)


def test_impossible_outer_ring_stack_is_rejected() -> None:
    bearing = BearingGeometry(
        "TOO-LARGE-PITCH", "deep_groove_ball", 0.020, 0.040, 0.014, 0.035, 0.008, 8
    )
    with pytest.raises(ValueError, match="outer ring"):
        build_simplified_bearing_layout(bearing)
