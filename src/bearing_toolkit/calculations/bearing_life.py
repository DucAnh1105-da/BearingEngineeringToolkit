# SPDX-License-Identifier: Apache-2.0
"""Basic rating-life calculation following the ISO 281 L10 relationship.

This module calculates the basic rating life only. It does not apply modified
life factors for reliability, lubrication, contamination, or fatigue limit.
"""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class BearingLifeResult:
    """Basic rating life in million revolutions and operating hours."""

    life_million_revolutions: float
    life_hours: float
    life_exponent: float


def calculate_basic_rating_life(
    dynamic_load_rating_n: float,
    equivalent_dynamic_load_n: float,
    rotational_speed_rpm: float,
    bearing_type: str = "ball",
) -> BearingLifeResult:
    """Calculate basic L10 life using L10 = (C/P)^p million revolutions.

    The life exponent is 3 for ball bearings and 10/3 for roller bearings.
    """
    inputs = {
        "dynamic_load_rating_n": dynamic_load_rating_n,
        "equivalent_dynamic_load_n": equivalent_dynamic_load_n,
        "rotational_speed_rpm": rotational_speed_rpm,
    }
    for name, value in inputs.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0.0
        ):
            raise ValueError(f"{name} must be a finite positive value")

    if bearing_type == "ball":
        exponent = 3.0
    elif bearing_type == "roller":
        exponent = 10.0 / 3.0
    else:
        raise ValueError("bearing_type must be 'ball' or 'roller'")

    life_million_revolutions = (
        dynamic_load_rating_n / equivalent_dynamic_load_n
    ) ** exponent
    life_hours = (
        life_million_revolutions * 1_000_000.0
        / (60.0 * rotational_speed_rpm)
    )

    return BearingLifeResult(
        life_million_revolutions=life_million_revolutions,
        life_hours=life_hours,
        life_exponent=exponent,
    )
