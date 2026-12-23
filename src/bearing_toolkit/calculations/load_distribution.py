# SPDX-License-Identifier: Apache-2.0
"""Simplified radial load distribution across rolling elements.

Assumptions: equally spaced elements, pure radial load, zero internal radial
clearance, zero nominal contact angle, no misalignment, and a rigid-ring
quasi-static model. This is a preliminary analytical approximation.
"""

from dataclasses import dataclass
from math import cos, isfinite, pi

from bearing_toolkit.core.bearing import BearingGeometry


@dataclass(frozen=True, slots=True)
class ElementLoad:
    """Normal load and angular position for one rolling element."""

    element_index: int
    angular_position_rad: float
    normal_load_n: float


@dataclass(frozen=True, slots=True)
class RadialLoadDistribution:
    """Calculated rolling-element load distribution."""

    applied_radial_load_n: float
    maximum_element_load_n: float
    reconstructed_radial_load_n: float
    element_loads: tuple[ElementLoad, ...]


def calculate_radial_load_distribution(
    bearing: BearingGeometry,
    radial_load_n: float,
    load_direction_deg: float = 0.0,
) -> RadialLoadDistribution:
    """Calculate approximate ball loads for a bearing under pure radial load.

    The assumed load law is Q_j = Q_max * max(cos(theta_j), 0)**(3/2).
    Q_max is obtained from radial equilibrium:
    F_r = sum(Q_j * cos(theta_j)).
    """
    if not isinstance(bearing, BearingGeometry):
        raise TypeError("bearing must be a BearingGeometry instance")
    if bearing.contact_angle_deg != 0.0:
        raise ValueError("the simplified radial model requires zero contact angle")
    if (
        isinstance(radial_load_n, bool)
        or not isinstance(radial_load_n, (int, float))
        or not isfinite(radial_load_n)
        or radial_load_n <= 0.0
    ):
        raise ValueError("radial_load_n must be a finite positive value")
    if (
        isinstance(load_direction_deg, bool)
        or not isinstance(load_direction_deg, (int, float))
        or not isfinite(load_direction_deg)
    ):
        raise ValueError("load_direction_deg must be a finite number")

    count = bearing.rolling_element_count
    load_direction_rad = load_direction_deg * pi / 180.0
    angular_positions = tuple(
        2.0 * pi * index / count for index in range(count)
    )
    cosines = tuple(
        max(cos(position - load_direction_rad), 0.0)
        for position in angular_positions
    )
    equilibrium_factor = sum(value**2.5 for value in cosines)
    if equilibrium_factor <= 0.0:
        raise RuntimeError("no rolling element can support the specified radial load")

    maximum_load = radial_load_n / equilibrium_factor
    element_loads = tuple(
        ElementLoad(
            element_index=index,
            angular_position_rad=position,
            normal_load_n=maximum_load * cosine**1.5,
        )
        for index, (position, cosine) in enumerate(zip(angular_positions, cosines, strict=True))
    )
    reconstructed_load = sum(
        element.normal_load_n
        * max(cos(element.angular_position_rad - load_direction_rad), 0.0)
        for element in element_loads
    )

    return RadialLoadDistribution(
        applied_radial_load_n=float(radial_load_n),
        maximum_element_load_n=maximum_load,
        reconstructed_radial_load_n=reconstructed_load,
        element_loads=element_loads,
    )
