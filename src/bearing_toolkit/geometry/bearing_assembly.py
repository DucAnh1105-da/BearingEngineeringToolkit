# SPDX-License-Identifier: Apache-2.0
"""Simplified bearing assembly layout for CAD and meshing prototypes."""

from dataclasses import dataclass
from math import cos, pi, sin

from bearing_toolkit.core.bearing import BearingGeometry


@dataclass(frozen=True, slots=True)
class BearingAssemblyLayout:
    """Radial positions for two simplified rings and equally spaced balls."""

    inner_ring_outer_radius_m: float
    outer_ring_inner_radius_m: float
    pitch_radius_m: float
    ball_radius_m: float
    width_m: float
    ball_centers_m: tuple[tuple[float, float, float], ...]


def build_simplified_bearing_layout(
    bearing: BearingGeometry,
) -> BearingAssemblyLayout:
    """Build a concentric ring-and-ball layout without raceway grooves.

    The inner and outer ring cylindrical surfaces are tangent to the balls.
    This is a visualization/meshing starting geometry, not a manufacturable
    bearing profile or a validated contact geometry.
    """
    if not isinstance(bearing, BearingGeometry):
        raise TypeError("bearing must be a BearingGeometry instance")

    pitch_radius = bearing.pitch_diameter_m / 2.0
    ball_radius = bearing.rolling_element_diameter_m / 2.0
    inner_ring_outer = pitch_radius - ball_radius
    outer_ring_inner = pitch_radius + ball_radius
    bore_radius = bearing.bore_diameter_m / 2.0
    outside_radius = bearing.outside_diameter_m / 2.0

    if inner_ring_outer <= bore_radius:
        raise ValueError("insufficient radial space for the simplified inner ring")
    if outer_ring_inner >= outside_radius:
        raise ValueError("insufficient radial space for the simplified outer ring")

    axial_center = bearing.width_m / 2.0
    centers = tuple(
        (
            pitch_radius * cos(2.0 * pi * index / bearing.rolling_element_count),
            pitch_radius * sin(2.0 * pi * index / bearing.rolling_element_count),
            axial_center,
        )
        for index in range(bearing.rolling_element_count)
    )

    return BearingAssemblyLayout(
        inner_ring_outer_radius_m=inner_ring_outer,
        outer_ring_inner_radius_m=outer_ring_inner,
        pitch_radius_m=pitch_radius,
        ball_radius_m=ball_radius,
        width_m=bearing.width_m,
        ball_centers_m=centers,
    )
