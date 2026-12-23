# SPDX-License-Identifier: Apache-2.0
"""Steady-window assessment for rotating-wall torque monitor histories."""

from dataclasses import asdict, dataclass
from math import isfinite
from statistics import fmean
from typing import Any


@dataclass(frozen=True, slots=True)
class RotatingWallTorqueHistoryAssessment:
    """Steady-window statistics from a Fluent rotor torque history."""

    sample_count: int
    window_size: int
    first_iteration: int
    last_iteration: int
    mean_torque_nm: float
    minimum_torque_nm: float
    maximum_torque_nm: float
    peak_to_peak_range_nm: float
    relative_range_percent: float | None
    sign_consistent: bool
    max_relative_range_percent: float
    stable: bool
    interpretation: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible assessment record."""
        return asdict(self)


def assess_rotating_wall_torque_history(
    iterations: tuple[int, ...],
    torque_values_nm: tuple[float, ...],
    *,
    window_size: int | None = None,
    max_relative_range_percent: float = 2.0,
) -> RotatingWallTorqueHistoryAssessment:
    """Assess the final torque-monitor window for a steady plateau.

    The torque series is expected to contain signed Fluent rotor-wall torque
    values at strictly increasing solver iterations. Statistics use absolute
    torque magnitudes because Fluent's sign depends on wall and axis
    conventions. A sign reversal within the final window is reported and
    prevents a stable assessment.
    """
    if not isinstance(iterations, tuple) or not isinstance(torque_values_nm, tuple):
        raise TypeError("iterations and torque_values_nm must be tuples")
    if len(iterations) != len(torque_values_nm):
        raise ValueError("iterations and torque_values_nm must have equal lengths")
    if len(iterations) < 2:
        raise ValueError("at least two torque monitor samples are required")
    selected_window_size = min(10, len(iterations)) if window_size is None else window_size
    if (
        isinstance(selected_window_size, bool)
        or not isinstance(selected_window_size, int)
        or not 2 <= selected_window_size <= len(iterations)
    ):
        raise ValueError("window_size must be an integer between 2 and sample count")
    if (
        isinstance(max_relative_range_percent, bool)
        or not isinstance(max_relative_range_percent, (int, float))
        or not isfinite(max_relative_range_percent)
        or max_relative_range_percent < 0.0
    ):
        raise ValueError("max_relative_range_percent must be finite and non-negative")

    previous = None
    for iteration in iterations:
        if isinstance(iteration, bool) or not isinstance(iteration, int) or iteration < 0:
            raise ValueError("iterations must contain non-negative integers")
        if previous is not None and iteration <= previous:
            raise ValueError("iterations must be strictly increasing")
        previous = iteration

    for value in torque_values_nm:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
        ):
            raise ValueError("torque_values_nm must contain finite numbers")

    window = torque_values_nm[-selected_window_size:]
    magnitudes = tuple(abs(float(value)) for value in window)
    nonzero_signs = {1 if value > 0.0 else -1 for value in window if value != 0.0}
    sign_consistent = len(nonzero_signs) <= 1
    mean_torque = fmean(magnitudes)
    minimum = min(magnitudes)
    maximum = max(magnitudes)
    peak_to_peak = maximum - minimum
    relative_range = (
        None if mean_torque == 0.0 else peak_to_peak / mean_torque * 100.0
    )
    range_passed = (
        peak_to_peak == 0.0
        if relative_range is None
        else relative_range <= float(max_relative_range_percent)
    )
    stable = sign_consistent and range_passed

    if not sign_consistent:
        interpretation = "Torque sign reverses within the final window."
    elif relative_range is None:
        interpretation = "Zero torque throughout the final window."
    elif stable:
        interpretation = "Final torque window is within the configured range limit."
    else:
        interpretation = "Final torque window exceeds the configured range limit."

    return RotatingWallTorqueHistoryAssessment(
        sample_count=len(iterations),
        window_size=selected_window_size,
        first_iteration=iterations[-selected_window_size],
        last_iteration=iterations[-1],
        mean_torque_nm=mean_torque,
        minimum_torque_nm=minimum,
        maximum_torque_nm=maximum,
        peak_to_peak_range_nm=peak_to_peak,
        relative_range_percent=relative_range,
        sign_consistent=sign_consistent,
        max_relative_range_percent=float(max_relative_range_percent),
        stable=stable,
        interpretation=interpretation,
    )
