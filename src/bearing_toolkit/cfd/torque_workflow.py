# SPDX-License-Identifier: Apache-2.0
"""Integrated stability and analytical comparison for imported torque histories."""

from dataclasses import asdict, dataclass
from typing import Any

from bearing_toolkit.cfd.torque_csv import RotatingWallTorqueCsvData
from bearing_toolkit.cfd.torque_history import RotatingWallTorqueHistoryAssessment
from bearing_toolkit.cfd.torque_validation import (
    RotatingWallTorqueComparison,
    compare_rotating_wall_torque,
)


@dataclass(frozen=True, slots=True)
class RotatingWallTorqueCsvValidationReport:
    """Combined monitor stability and analytical torque comparison."""

    history_assessment: RotatingWallTorqueHistoryAssessment
    torque_comparison: RotatingWallTorqueComparison
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        """Return a nested JSON-compatible validation report."""
        return asdict(self)


def validate_rotating_wall_torque_csv(
    history: RotatingWallTorqueCsvData,
    analytical_torque_nm: float,
    *,
    window_size: int | None = None,
    max_relative_range_percent: float = 2.0,
    relative_error_limit_percent: float = 5.0,
    absolute_error_limit_nm: float = 1.0e-12,
) -> RotatingWallTorqueCsvValidationReport:
    """Assess final-window stability and compare its mean torque to Couette theory.

    The comparison uses the mean absolute torque in the selected final window.
    Overall acceptance requires both the monitor stability screen and the
    analytical comparison to pass their independently configured limits.
    """
    if not isinstance(history, RotatingWallTorqueCsvData):
        raise TypeError("history must be a RotatingWallTorqueCsvData instance")

    stability = history.assess(
        window_size=window_size,
        max_relative_range_percent=max_relative_range_percent,
    )
    comparison = compare_rotating_wall_torque(
        analytical_torque_nm,
        stability.mean_torque_nm,
        relative_error_limit_percent=relative_error_limit_percent,
        absolute_error_limit_nm=absolute_error_limit_nm,
    )
    return RotatingWallTorqueCsvValidationReport(
        history_assessment=stability,
        torque_comparison=comparison,
        passed=stability.stable and comparison.passed,
    )
