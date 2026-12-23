# SPDX-License-Identifier: Apache-2.0
"""Structured evidence metadata for a rotating-wall Fluent validation run."""

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any


@dataclass(frozen=True, slots=True)
class RotatingWallFluentEvidenceManifest:
    """Record solver, geometry, boundary, and monitor metadata for a Fluent run.

    This manifest records user-supplied metadata; it does not authenticate files,
    inspect a Fluent case, or prove that a solver run actually occurred.
    """

    fluent_version: str
    pyfluent_version: str
    case_file: str
    mesh_file: str
    rotor_wall_zone: str
    housing_wall_zone: str
    torque_monitor_csv: str
    angular_velocity_rad_s: float
    rotation_axis_origin_m: tuple[float, float, float]
    rotation_axis_direction: tuple[float, float, float]
    analytical_torque_nm: float
    live_solver_run_completed: bool = False
    solver_iterations: int = 0
    validation_report_passed: bool | None = None

    def __post_init__(self) -> None:
        """Reject incomplete or physically invalid evidence metadata."""
        text_fields = (
            "fluent_version",
            "pyfluent_version",
            "case_file",
            "mesh_file",
            "rotor_wall_zone",
            "housing_wall_zone",
            "torque_monitor_csv",
        )
        for name in text_fields:
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if self.rotor_wall_zone == self.housing_wall_zone:
            raise ValueError("rotor_wall_zone and housing_wall_zone must be different")

        for name, value in (
            ("angular_velocity_rad_s", self.angular_velocity_rad_s),
            ("analytical_torque_nm", self.analytical_torque_nm),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError(f"{name} must be a finite number")
        if self.analytical_torque_nm < 0.0:
            raise ValueError("analytical_torque_nm must be non-negative")

        for name, vector in (
            ("rotation_axis_origin_m", self.rotation_axis_origin_m),
            ("rotation_axis_direction", self.rotation_axis_direction),
        ):
            if not isinstance(vector, tuple) or len(vector) != 3:
                raise ValueError(f"{name} must be a three-component tuple")
            if any(
                isinstance(component, bool)
                or not isinstance(component, (int, float))
                or not isfinite(component)
                for component in vector
            ):
                raise ValueError(f"{name} must contain finite numbers")
        if sum(component * component for component in self.rotation_axis_direction) == 0.0:
            raise ValueError("rotation_axis_direction must be non-zero")

        if not isinstance(self.live_solver_run_completed, bool):
            raise ValueError("live_solver_run_completed must be a boolean")
        if (
            isinstance(self.solver_iterations, bool)
            or not isinstance(self.solver_iterations, int)
            or self.solver_iterations < 0
        ):
            raise ValueError("solver_iterations must be a non-negative integer")
        if self.validation_report_passed is not None and not isinstance(
            self.validation_report_passed, bool
        ):
            raise ValueError("validation_report_passed must be a boolean or None")

        if self.live_solver_run_completed:
            if self.solver_iterations <= 0:
                raise ValueError("completed live runs require solver_iterations > 0")
            if self.validation_report_passed is None:
                raise ValueError("completed live runs require a validation result")

    @property
    def live_validation_passed(self) -> bool:
        """Return true only when a live run is declared complete and passed."""
        return self.live_solver_run_completed and self.validation_report_passed is True

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible evidence manifest."""
        return asdict(self)
