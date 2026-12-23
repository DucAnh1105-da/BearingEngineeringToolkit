# SPDX-License-Identifier: Apache-2.0
"""Kinematic characteristic-frequency estimates for rolling ball bearings."""

from dataclasses import dataclass
from math import cos, isfinite, pi

from bearing_toolkit.core.bearing import BearingGeometry


@dataclass(frozen=True, slots=True)
class BearingFrequencies:
    """Idealized bearing characteristic frequencies in hertz."""

    shaft_frequency_hz: float
    fundamental_train_frequency_hz: float
    ball_pass_frequency_outer_hz: float
    ball_pass_frequency_inner_hz: float
    ball_spin_frequency_hz: float


def calculate_bearing_frequencies(
    bearing: BearingGeometry,
    shaft_speed_rpm: float,
) -> BearingFrequencies:
    """Estimate FTF, BPFO, BPFI, and BSF for a ball bearing.

    Assumptions: inner ring rotates, outer ring is stationary, rolling elements
    are equally spaced, and ideal pure rolling occurs without slip.
    """
    if not isinstance(bearing, BearingGeometry):
        raise TypeError("bearing must be a BearingGeometry instance")
    if "ball" not in bearing.bearing_type.lower():
        raise ValueError("characteristic-frequency model currently supports ball bearings only")
    if (
        isinstance(shaft_speed_rpm, bool)
        or not isinstance(shaft_speed_rpm, (int, float))
        or not isfinite(shaft_speed_rpm)
        or shaft_speed_rpm <= 0.0
    ):
        raise ValueError("shaft_speed_rpm must be a finite positive value")

    rolling_ratio = (
        bearing.rolling_element_diameter_m / bearing.pitch_diameter_m
    )
    if not 0.0 < rolling_ratio < 1.0:
        raise ValueError(
            "rolling-element diameter must be smaller than pitch diameter"
        )

    shaft_frequency = shaft_speed_rpm / 60.0
    contact_angle = bearing.contact_angle_deg * pi / 180.0
    geometry_factor = rolling_ratio * cos(contact_angle)
    element_count = bearing.rolling_element_count

    ftf = 0.5 * shaft_frequency * (1.0 - geometry_factor)
    bpfo = 0.5 * element_count * shaft_frequency * (1.0 - geometry_factor)
    bpfi = 0.5 * element_count * shaft_frequency * (1.0 + geometry_factor)
    bsf = (
        bearing.pitch_diameter_m
        / (2.0 * bearing.rolling_element_diameter_m)
        * shaft_frequency
        * (1.0 - geometry_factor**2)
    )

    return BearingFrequencies(
        shaft_frequency_hz=shaft_frequency,
        fundamental_train_frequency_hz=ftf,
        ball_pass_frequency_outer_hz=bpfo,
        ball_pass_frequency_inner_hz=bpfi,
        ball_spin_frequency_hz=bsf,
    )
