# SPDX-License-Identifier: Apache-2.0
"""Bearing-specific geometry descriptors and CFD boundary-zone validation."""

from dataclasses import dataclass
from math import isfinite

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry.bearing_assembly import build_simplified_bearing_layout


@dataclass(frozen=True, slots=True)
class CylindricalComponentGeometry:
    """Annular cylindrical envelope for a bearing ring or cage."""

    name: str
    inner_radius_m: float
    outer_radius_m: float
    axial_start_m: float
    axial_end_m: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        for field_name in (
            "inner_radius_m",
            "outer_radius_m",
            "axial_start_m",
            "axial_end_m",
        ):
            value = getattr(self, field_name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError(f"{field_name} must be a finite number")
        if self.inner_radius_m < 0.0 or self.outer_radius_m <= self.inner_radius_m:
            raise ValueError("radii must satisfy 0 <= inner_radius_m < outer_radius_m")
        if self.axial_start_m < 0.0 or self.axial_end_m <= self.axial_start_m:
            raise ValueError("axial bounds must satisfy 0 <= start < end")


@dataclass(frozen=True, slots=True)
class RollingElementGeometry:
    """Spherical rolling-element descriptor in bearing assembly coordinates."""

    name: str
    radius_m: float
    center_m: tuple[float, float, float]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        if (
            isinstance(self.radius_m, bool)
            or not isinstance(self.radius_m, (int, float))
            or not isfinite(self.radius_m)
            or self.radius_m <= 0.0
        ):
            raise ValueError("radius_m must be finite and positive")
        if not isinstance(self.center_m, tuple) or len(self.center_m) != 3:
            raise ValueError("center_m must be a three-component tuple")
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            for value in self.center_m
        ):
            raise ValueError("center_m values must be finite numbers")


@dataclass(frozen=True, slots=True)
class CageGeometry:
    """Simplified cage envelope; pocket and strut geometry are not represented."""

    envelope: CylindricalComponentGeometry
    pocket_count: int

    def __post_init__(self) -> None:
        if not isinstance(self.envelope, CylindricalComponentGeometry):
            raise TypeError("envelope must be CylindricalComponentGeometry")
        if isinstance(self.pocket_count, bool) or not isinstance(self.pocket_count, int):
            raise ValueError("pocket_count must be a positive integer")
        if self.pocket_count < 1:
            raise ValueError("pocket_count must be a positive integer")


@dataclass(frozen=True, slots=True)
class LubricantDomainEnvelope:
    """Cylindrical envelope for oil around the simplified bearing assembly."""

    inner_radius_m: float
    outer_radius_m: float
    axial_start_m: float
    axial_end_m: float

    def __post_init__(self) -> None:
        values = (
            self.inner_radius_m,
            self.outer_radius_m,
            self.axial_start_m,
            self.axial_end_m,
        )
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            for value in values
        ):
            raise ValueError("lubricant-domain bounds must be finite numbers")
        if self.inner_radius_m < 0.0 or self.outer_radius_m <= self.inner_radius_m:
            raise ValueError("lubricant radii must satisfy 0 <= inner < outer")
        if self.axial_start_m < 0.0 or self.axial_end_m <= self.axial_start_m:
            raise ValueError("lubricant axial bounds must satisfy 0 <= start < end")

    @property
    def radial_gap_m(self) -> float:
        """Return the radial thickness of the cylindrical envelope."""
        return self.outer_radius_m - self.inner_radius_m


@dataclass(frozen=True, slots=True)
class BoundaryZone:
    """Named Fluent zone descriptor with an explicit motion-model status."""

    name: str
    role: str
    motion_model: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("zone name must be a non-empty string")
        if self.role not in {
            "fluid_volume",
            "inner_ring_wall",
            "outer_ring_wall",
            "rolling_element_wall",
            "cage_wall",
            "inlet",
            "outlet",
        }:
            raise ValueError(f"unsupported boundary-zone role: {self.role!r}")
        if self.motion_model not in {
            "not_applicable",
            "stationary",
            "prescribed_rigid_motion",
            "unresolved",
        }:
            raise ValueError(f"unsupported motion_model: {self.motion_model!r}")
        if self.role == "fluid_volume" and self.motion_model != "not_applicable":
            raise ValueError("fluid_volume zones must use motion_model='not_applicable'")
        if self.role != "fluid_volume" and self.motion_model == "not_applicable":
            raise ValueError("boundary zones require an explicit motion model")


@dataclass(frozen=True, slots=True)
class BoundaryZoneRegistry:
    """Unique named zones required by a bearing CFD preparation layout."""

    zones: tuple[BoundaryZone, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.zones, tuple) or not self.zones:
            raise ValueError("zones must be a non-empty tuple")
        if any(not isinstance(zone, BoundaryZone) for zone in self.zones):
            raise TypeError("zones must contain BoundaryZone values")
        if len({zone.name for zone in self.zones}) != len(self.zones):
            raise ValueError("boundary zone names must be unique")
        roles = {zone.role for zone in self.zones}
        required = {
            "fluid_volume",
            "inner_ring_wall",
            "outer_ring_wall",
            "rolling_element_wall",
        }
        if missing := required - roles:
            raise ValueError("missing required zone roles: " + ", ".join(sorted(missing)))
        if sum(zone.role == "fluid_volume" for zone in self.zones) != 1:
            raise ValueError("exactly one fluid_volume zone is required")
        for role in required - {"fluid_volume"}:
            if sum(zone.role == role for zone in self.zones) != 1:
                raise ValueError(f"exactly one {role!r} zone is required")
        for role in ("cage_wall", "inlet", "outlet"):
            if sum(zone.role == role for zone in self.zones) > 1:
                raise ValueError(f"at most one {role!r} zone is supported")

    def by_role(self, role: str) -> tuple[BoundaryZone, ...]:
        """Return all registered zones assigned to one semantic role."""
        return tuple(zone for zone in self.zones if zone.role == role)


@dataclass(frozen=True, slots=True)
class BearingCfdLayout:
    """Traceable ring, rolling-element, cage, oil-envelope, and zone descriptors."""

    designation: str
    inner_ring: CylindricalComponentGeometry
    outer_ring: CylindricalComponentGeometry
    rolling_elements: tuple[RollingElementGeometry, ...]
    cage: CageGeometry | None
    lubricant_domain: LubricantDomainEnvelope
    boundary_zones: BoundaryZoneRegistry

    def __post_init__(self) -> None:
        if not isinstance(self.designation, str) or not self.designation.strip():
            raise ValueError("designation must be a non-empty string")
        if not isinstance(self.inner_ring, CylindricalComponentGeometry):
            raise TypeError("inner_ring must be CylindricalComponentGeometry")
        if not isinstance(self.outer_ring, CylindricalComponentGeometry):
            raise TypeError("outer_ring must be CylindricalComponentGeometry")
        if not isinstance(self.lubricant_domain, LubricantDomainEnvelope):
            raise TypeError("lubricant_domain must be LubricantDomainEnvelope")
        if not isinstance(self.boundary_zones, BoundaryZoneRegistry):
            raise TypeError("boundary_zones must be BoundaryZoneRegistry")
        if not isinstance(self.rolling_elements, tuple) or any(
            not isinstance(item, RollingElementGeometry) for item in self.rolling_elements
        ):
            raise TypeError("rolling_elements must be a tuple of RollingElementGeometry")
        if self.inner_ring.outer_radius_m >= self.outer_ring.inner_radius_m:
            raise ValueError("inner ring must leave positive radial clearance to outer ring")
        if not self.rolling_elements:
            raise ValueError("at least one rolling element is required")
        if len({item.name for item in self.rolling_elements}) != len(self.rolling_elements):
            raise ValueError("rolling-element names must be unique")
        domain = self.lubricant_domain
        if domain.inner_radius_m != self.inner_ring.outer_radius_m:
            raise ValueError("lubricant inner radius must match inner-ring outer radius")
        if domain.outer_radius_m != self.outer_ring.inner_radius_m:
            raise ValueError("lubricant outer radius must match outer-ring inner radius")
        if (domain.axial_start_m, domain.axial_end_m) != (
            self.inner_ring.axial_start_m,
            self.inner_ring.axial_end_m,
        ):
            raise ValueError("lubricant axial extent must match the ring extent")
        radial_tolerance_m = 1.0e-12 * max(domain.outer_radius_m, 1.0)
        for element in self.rolling_elements:
            radius = (element.center_m[0] ** 2 + element.center_m[1] ** 2) ** 0.5
            if radius - element.radius_m < domain.inner_radius_m - radial_tolerance_m:
                raise ValueError(f"{element.name} intersects the inner-ring envelope")
            if radius + element.radius_m > domain.outer_radius_m + radial_tolerance_m:
                raise ValueError(f"{element.name} intersects the outer-ring envelope")
            if not (
                domain.axial_start_m + element.radius_m
                <= element.center_m[2]
                <= domain.axial_end_m - element.radius_m
            ):
                raise ValueError(f"{element.name} extends beyond the axial ring bounds")
        if self.cage is not None and not isinstance(self.cage, CageGeometry):
            raise TypeError("cage must be CageGeometry or None")
        cage_zones = self.boundary_zones.by_role("cage_wall")
        if bool(cage_zones) != (self.cage is not None):
            raise ValueError("cage geometry and cage_wall zone must be declared together")
        if self.cage is not None:
            cage_envelope = self.cage.envelope
            if self.cage.pocket_count != len(self.rolling_elements):
                raise ValueError("cage pocket_count must match the rolling-element count")
            if not (
                domain.inner_radius_m
                <= cage_envelope.inner_radius_m
                < cage_envelope.outer_radius_m
                <= domain.outer_radius_m
            ):
                raise ValueError("cage radial envelope must fit inside the lubricant envelope")
            if not (
                domain.axial_start_m
                <= cage_envelope.axial_start_m
                < cage_envelope.axial_end_m
                <= domain.axial_end_m
            ):
                raise ValueError("cage axial envelope must fit inside the ring extent")


def build_bearing_cfd_layout(
    bearing: BearingGeometry,
    *,
    cage: CageGeometry | None = None,
    inner_ring_motion_model: str = "prescribed_rigid_motion",
) -> BearingCfdLayout:
    """Build preliminary bearing-specific descriptors from supplied dimensions.

    The lubricant domain is an annular envelope, not a Boolean fluid volume.
    Rolling-element and cage motion remains unresolved unless later CFD features
    provide independently justified kinematics.
    """
    if not isinstance(bearing, BearingGeometry):
        raise TypeError("bearing must be a BearingGeometry instance")
    if inner_ring_motion_model not in {"stationary", "prescribed_rigid_motion"}:
        raise ValueError(
            "inner_ring_motion_model must be 'stationary' or 'prescribed_rigid_motion'"
        )
    if cage is not None and not isinstance(cage, CageGeometry):
        raise TypeError("cage must be CageGeometry or None")

    assembly = build_simplified_bearing_layout(bearing)
    width = bearing.width_m
    inner = CylindricalComponentGeometry(
        name="inner-ring",
        inner_radius_m=bearing.bore_diameter_m / 2.0,
        outer_radius_m=assembly.inner_ring_outer_radius_m,
        axial_start_m=0.0,
        axial_end_m=width,
    )
    outer = CylindricalComponentGeometry(
        name="outer-ring",
        inner_radius_m=assembly.outer_ring_inner_radius_m,
        outer_radius_m=bearing.outside_diameter_m / 2.0,
        axial_start_m=0.0,
        axial_end_m=width,
    )
    balls = tuple(
        RollingElementGeometry(
            name=f"rolling-element-{index + 1:02d}",
            radius_m=assembly.ball_radius_m,
            center_m=center,
        )
        for index, center in enumerate(assembly.ball_centers_m)
    )
    zone_values = [
        BoundaryZone("oil-domain", "fluid_volume", "not_applicable"),
        BoundaryZone("inner-ring-wall", "inner_ring_wall", inner_ring_motion_model),
        BoundaryZone("outer-ring-wall", "outer_ring_wall", "stationary"),
        BoundaryZone("rolling-element-walls", "rolling_element_wall", "unresolved"),
    ]
    if cage is not None:
        zone_values.append(BoundaryZone("cage-wall", "cage_wall", "unresolved"))
    registry = BoundaryZoneRegistry(tuple(zone_values))

    return BearingCfdLayout(
        designation=bearing.designation,
        inner_ring=inner,
        outer_ring=outer,
        rolling_elements=balls,
        cage=cage,
        lubricant_domain=LubricantDomainEnvelope(
            inner_radius_m=inner.outer_radius_m,
            outer_radius_m=outer.inner_radius_m,
            axial_start_m=0.0,
            axial_end_m=width,
        ),
        boundary_zones=registry,
    )
