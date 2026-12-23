# SPDX-License-Identifier: Apache-2.0
"""Comparison utilities for analytical and Fluent rotating-wall torque results."""
from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any


@dataclass(frozen=True, slots=True)
class RotatingWallTorqueComparison:
    """Magnitude-based comparison between Couette and simulated rotor torque."""
    analytical_torque_nm: float
    simulated_torque_nm: float
    absolute_error_nm: float
    relative_error_percent: float | None
    relative_error_limit_percent: float
    absolute_error_limit_nm: float
    passed: bool
    interpretation: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible comparison record."""
        return asdict(self)


def compare_rotating_wall_torque(
    analytical_torque_nm: float,
    simulated_torque_nm: float,
    *,
    relative_error_limit_percent: float = 5.0,
    absolute_error_limit_nm: float = 1.0e-12,
) -> RotatingWallTorqueComparison:
    """Compare torque magnitudes against combined absolute/relative limits.

    Fluent wall torque can be reported with a sign determined by the selected
    wall and axis convention. This comparison therefore uses magnitudes.
    Relative error is undefined when the analytical torque is zero.
    """
    values = (
        ("analytical_torque_nm", analytical_torque_nm),
        ("simulated_torque_nm", simulated_torque_nm),
        ("relative_error_limit_percent", relative_error_limit_percent),
        ("absolute_error_limit_nm", absolute_error_limit_nm),
    )
    for name, value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{name} must be a finite number")
    if analytical_torque_nm < 0.0:
        raise ValueError("analytical_torque_nm must be non-negative")
    if relative_error_limit_percent < 0.0:
        raise ValueError("relative_error_limit_percent must be non-negative")
    if absolute_error_limit_nm < 0.0:
        raise ValueError("absolute_error_limit_nm must be non-negative")

    analytical = float(analytical_torque_nm)
    simulated = abs(float(simulated_torque_nm))
    absolute_error = abs(simulated - analytical)
    relative_error = None if analytical == 0.0 else absolute_error / analytical * 100.0
    allowed_error = max(
        float(absolute_error_limit_nm),
        analytical * float(relative_error_limit_percent) / 100.0,
    )
    passed = absolute_error <= allowed_error
    if analytical == 0.0:
        interpretation = "Zero analytical reference: assessed using absolute tolerance only."
    elif passed:
        interpretation = "Torque magnitudes are within the configured tolerance."
    else:
        interpretation = "Torque magnitudes exceed the configured tolerance."

    return RotatingWallTorqueComparison(
        analytical_torque_nm=analytical,
        simulated_torque_nm=simulated,
        absolute_error_nm=absolute_error,
        relative_error_percent=relative_error,
        relative_error_limit_percent=float(relative_error_limit_percent),
        absolute_error_limit_nm=float(absolute_error_limit_nm),
        passed=passed,
        interpretation=interpretation,
    )
