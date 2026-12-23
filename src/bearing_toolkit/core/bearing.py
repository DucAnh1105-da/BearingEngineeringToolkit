# SPDX-License-Identifier: Apache-2.0
"""Geometric data model for a rolling-element bearing.

All dimensions are stored in metres and angles in degrees. The model validates
basic geometric consistency but does not infer missing catalog dimensions.
"""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class BearingGeometry:
    """Immutable user-supplied bearing geometry expressed in SI units."""

    designation: str
    bearing_type: str
    bore_diameter_m: float
    outside_diameter_m: float
    width_m: float
    pitch_diameter_m: float
    rolling_element_diameter_m: float
    rolling_element_count: int
    contact_angle_deg: float = 0.0

    def __post_init__(self) -> None:
        """Reject invalid values and inconsistent basic diameter ordering."""
        if not isinstance(self.designation, str) or not self.designation.strip():
            raise ValueError("designation must not be empty")
        if not isinstance(self.bearing_type, str) or not self.bearing_type.strip():
            raise ValueError("bearing_type must not be empty")

        dimensions = {
            "bore_diameter_m": self.bore_diameter_m,
            "outside_diameter_m": self.outside_diameter_m,
            "width_m": self.width_m,
            "pitch_diameter_m": self.pitch_diameter_m,
            "rolling_element_diameter_m": self.rolling_element_diameter_m,
        }
        for name, value in dimensions.items():
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{name} must be a finite positive value in metres")

        if not self.bore_diameter_m < self.pitch_diameter_m < self.outside_diameter_m:
            raise ValueError("diameters must satisfy bore < pitch < outside diameter")

        if isinstance(self.rolling_element_count, bool) or not isinstance(
            self.rolling_element_count, int
        ):
            raise TypeError("rolling_element_count must be an integer")
        if self.rolling_element_count < 3:
            raise ValueError("rolling_element_count must be at least 3")

        if (
            isinstance(self.contact_angle_deg, bool)
            or not isinstance(self.contact_angle_deg, (int, float))
            or not isfinite(self.contact_angle_deg)
        ):
            raise ValueError("contact_angle_deg must be a finite number")
        if not 0 <= self.contact_angle_deg < 90:
            raise ValueError("contact_angle_deg must be in the range [0, 90)")
