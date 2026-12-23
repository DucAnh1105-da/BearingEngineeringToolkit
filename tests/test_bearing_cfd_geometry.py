from dataclasses import replace

import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry import (
    BearingCfdLayout,
    BoundaryZone,
    BoundaryZoneRegistry,
    CageGeometry,
    CylindricalComponentGeometry,
    LubricantDomainEnvelope,
    build_bearing_cfd_layout,
)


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


def test_builds_ring_ball_domain_and_zone_descriptors(bearing: BearingGeometry) -> None:
    layout = build_bearing_cfd_layout(bearing)

    assert layout.designation == bearing.designation
    assert len(layout.rolling_elements) == bearing.rolling_element_count
    assert layout.lubricant_domain.radial_gap_m == pytest.approx(0.006)
    assert layout.boundary_zones.by_role("inner_ring_wall")[0].motion_model == (
        "prescribed_rigid_motion"
    )
    assert layout.boundary_zones.by_role("outer_ring_wall")[0].motion_model == "stationary"
    assert layout.boundary_zones.by_role("rolling_element_wall")[0].motion_model == "unresolved"


def test_inner_ring_can_be_declared_stationary(bearing: BearingGeometry) -> None:
    layout = build_bearing_cfd_layout(bearing, inner_ring_motion_model="stationary")

    assert layout.boundary_zones.by_role("inner_ring_wall")[0].motion_model == "stationary"


def test_cage_descriptor_requires_matching_pockets_and_containment(
    bearing: BearingGeometry,
) -> None:
    cage = CageGeometry(
        envelope=CylindricalComponentGeometry(
            "cage",
            inner_radius_m=0.0155,
            outer_radius_m=0.0195,
            axial_start_m=0.003,
            axial_end_m=0.011,
        ),
        pocket_count=bearing.rolling_element_count,
    )

    layout = build_bearing_cfd_layout(bearing, cage=cage)

    assert layout.cage == cage
    assert layout.boundary_zones.by_role("cage_wall")[0].motion_model == "unresolved"


def test_rejects_cage_with_wrong_pocket_count(bearing: BearingGeometry) -> None:
    cage = CageGeometry(
        envelope=CylindricalComponentGeometry("cage", 0.0155, 0.0195, 0.003, 0.011),
        pocket_count=7,
    )

    with pytest.raises(ValueError, match="pocket_count"):
        build_bearing_cfd_layout(bearing, cage=cage)


def test_rejects_rolling_element_intersection_with_ring_envelope(
    bearing: BearingGeometry,
) -> None:
    layout = build_bearing_cfd_layout(bearing)
    shifted_ball = replace(layout.rolling_elements[0], center_m=(0.010, 0.0, 0.007))
    elements = (shifted_ball, *layout.rolling_elements[1:])

    with pytest.raises(ValueError, match="inner-ring envelope"):
        BearingCfdLayout(
            designation=layout.designation,
            inner_ring=layout.inner_ring,
            outer_ring=layout.outer_ring,
            rolling_elements=elements,
            cage=None,
            lubricant_domain=layout.lubricant_domain,
            boundary_zones=layout.boundary_zones,
        )


def test_zone_registry_rejects_duplicate_names() -> None:
    zones = (
        BoundaryZone("oil", "fluid_volume", "not_applicable"),
        BoundaryZone("inner", "inner_ring_wall", "stationary"),
        BoundaryZone("outer", "outer_ring_wall", "stationary"),
        BoundaryZone("rolling", "rolling_element_wall", "unresolved"),
        BoundaryZone("inner", "inlet", "stationary"),
    )

    with pytest.raises(ValueError, match="unique"):
        BoundaryZoneRegistry(zones)


@pytest.mark.parametrize(
    "duplicate_role",
    ["inner_ring_wall", "outer_ring_wall", "rolling_element_wall", "inlet", "outlet"],
)
def test_zone_registry_rejects_duplicate_roles(duplicate_role: str) -> None:
    base_zones = (
        BoundaryZone("oil", "fluid_volume", "not_applicable"),
        BoundaryZone("inner-a", "inner_ring_wall", "stationary"),
        BoundaryZone("outer", "outer_ring_wall", "stationary"),
        BoundaryZone("rolling", "rolling_element_wall", "unresolved"),
    )
    duplicate_zones = tuple(
        BoundaryZone(f"extra-{index}", duplicate_role, "stationary")
        for index in range(2 if duplicate_role in {"inlet", "outlet"} else 1)
    )

    with pytest.raises(ValueError, match="exactly one|at most one"):
        BoundaryZoneRegistry((*base_zones, *duplicate_zones))


def test_boundary_zone_rejects_unsupported_role() -> None:
    with pytest.raises(ValueError, match="unsupported boundary-zone role"):
        BoundaryZone("mystery", "unknown-role", "stationary")


@pytest.mark.parametrize(
    "geometry",
    [
        ("bad-inner", -0.001, 0.010, 0.0, 0.010),
        ("bad-radial", 0.010, 0.010, 0.0, 0.010),
        ("bad-axial", 0.001, 0.010, 0.010, 0.010),
        ("nan-bound", 0.001, float("nan"), 0.0, 0.010),
    ],
)
def test_cylindrical_geometry_rejects_invalid_dimensions(geometry) -> None:
    name, inner_radius, outer_radius, axial_start, axial_end = geometry
    with pytest.raises(ValueError):
        CylindricalComponentGeometry(
            name,
            inner_radius,
            outer_radius,
            axial_start,
            axial_end,
        )


def test_zone_registry_requires_essential_boundary_roles() -> None:
    zones = (
        BoundaryZone("oil", "fluid_volume", "not_applicable"),
        BoundaryZone("inner", "inner_ring_wall", "stationary"),
        BoundaryZone("outer", "outer_ring_wall", "stationary"),
    )

    with pytest.raises(ValueError, match="rolling_element_wall"):
        BoundaryZoneRegistry(zones)


def test_rejects_lubricant_domain_that_does_not_match_rings(
    bearing: BearingGeometry,
) -> None:
    layout = build_bearing_cfd_layout(bearing)
    domain = LubricantDomainEnvelope(0.031, 0.038, 0.0, bearing.width_m)

    with pytest.raises(ValueError, match="match inner-ring"):
        BearingCfdLayout(
            designation=layout.designation,
            inner_ring=layout.inner_ring,
            outer_ring=layout.outer_ring,
            rolling_elements=layout.rolling_elements,
            cage=None,
            lubricant_domain=domain,
            boundary_zones=layout.boundary_zones,
        )


def test_rejects_rolling_element_extending_past_axial_bounds(
    bearing: BearingGeometry,
) -> None:
    layout = build_bearing_cfd_layout(bearing)
    shifted_ball = replace(
        layout.rolling_elements[0],
        center_m=(layout.rolling_elements[0].center_m[0], 0.0, 0.001),
    )

    with pytest.raises(ValueError, match="axial ring bounds"):
        BearingCfdLayout(
            designation=layout.designation,
            inner_ring=layout.inner_ring,
            outer_ring=layout.outer_ring,
            rolling_elements=(shifted_ball, *layout.rolling_elements[1:]),
            cage=None,
            lubricant_domain=layout.lubricant_domain,
            boundary_zones=layout.boundary_zones,
        )
