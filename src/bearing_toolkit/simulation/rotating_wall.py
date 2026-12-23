# SPDX-License-Identifier: Apache-2.0
"""PyFluent automation for rotating and stationary wall boundaries."""

from dataclasses import dataclass
from typing import Any

from bearing_toolkit.cfd.rotating_wall import RotatingWallPreparation


@dataclass(frozen=True, slots=True)
class RotatingWallConfigurationResult:
    """Boundary-condition values successfully submitted to PyFluent."""

    rotating_wall_zone_name: str
    stationary_wall_zone_name: str
    angular_velocity_rad_s: float
    rotation_axis_origin_m: tuple[float, float, float]
    rotation_axis_direction: tuple[float, float, float]
    relative_to_adjacent_cell_zone: bool
    velocity_specification: str


def _zone_names(wall_collection: Any) -> set[str]:
    """Return named wall zones exposed by the PyFluent collection."""
    getter = getattr(wall_collection, "get_object_names", None)
    if callable(getter):
        return {str(name) for name in getter()}
    child_names = getattr(wall_collection, "child_names", None)
    if child_names is not None:
        return {str(name) for name in child_names}
    if isinstance(wall_collection, dict):
        return {str(name) for name in wall_collection}
    raise TypeError("PyFluent wall collection does not expose zone names")


def configure_rotating_wall_boundaries(
    session: Any,
    preparation: RotatingWallPreparation,
) -> RotatingWallConfigurationResult:
    """Configure one rotating wall and one stationary wall through PyFluent.

    Uses the documented solver settings hierarchy:
    wall_motion='Moving Wall', velocity_spec='Rotational', rotation speed,
    axis origin, and axis direction. The wall motion is specified relative to
    the absolute frame (relative=False). The outer housing wall is explicitly
    set to stationary.

    This function changes the active Fluent session. It does not initialize,
    iterate, save, or validate a solver solution.
    """
    if not isinstance(preparation, RotatingWallPreparation):
        raise TypeError("preparation must be a RotatingWallPreparation instance")
    client = session.client
    walls = client.settings.setup.boundary_conditions.wall
    available = _zone_names(walls)
    required = {
        preparation.rotating_wall_zone_name,
        preparation.stationary_wall_zone_name,
    }
    missing = sorted(required - available)
    if missing:
        raise ValueError(
            "Required Fluent wall zones are missing: " + ", ".join(missing)
        )

    rotating_momentum = walls[
        preparation.rotating_wall_zone_name
    ].momentum
    rotating_momentum.wall_motion.set_state("Moving Wall")
    rotating_momentum.relative.set_state(False)
    rotating_momentum.velocity_spec.set_state("Rotational")
    rotating_momentum.rotation_speed.value.set_state(
        preparation.angular_velocity_rad_s
    )
    rotating_momentum.rotation_axis_origin.set_state(
        list(preparation.rotation_axis_origin_m)
    )
    rotating_momentum.rotation_axis_direction.set_state(
        list(preparation.rotation_axis_unit_vector)
    )

    stationary_momentum = walls[
        preparation.stationary_wall_zone_name
    ].momentum
    stationary_momentum.wall_motion.set_state("Stationary Wall")

    return RotatingWallConfigurationResult(
        rotating_wall_zone_name=preparation.rotating_wall_zone_name,
        stationary_wall_zone_name=preparation.stationary_wall_zone_name,
        angular_velocity_rad_s=preparation.angular_velocity_rad_s,
        rotation_axis_origin_m=preparation.rotation_axis_origin_m,
        rotation_axis_direction=preparation.rotation_axis_unit_vector,
        relative_to_adjacent_cell_zone=False,
        velocity_specification="Rotational",
    )


@dataclass(frozen=True, slots=True)
class RotatingWallValidationCheck:
    """One read-back comparison against the intended boundary state."""

    name: str
    expected: str
    actual: str
    passed: bool


@dataclass(frozen=True, slots=True)
class RotatingWallValidationReport:
    """Read-back validation of the rotating and stationary wall settings."""

    checks: tuple[RotatingWallValidationCheck, ...]

    @property
    def passed(self) -> bool:
        """Return true only when every boundary setting matches."""
        return bool(self.checks) and all(check.passed for check in self.checks)


def _read_setting(setting: Any) -> Any:
    """Read one PyFluent setting value."""
    getter = getattr(setting, "get_state", None)
    if not callable(getter):
        raise TypeError("PyFluent setting does not expose get_state()")
    return getter()


def _matches(actual: Any, expected: Any, tolerance: float) -> bool:
    """Compare scalar or vector setting values with numeric tolerance."""
    if isinstance(expected, bool) or isinstance(expected, str):
        return actual == expected
    if isinstance(expected, (tuple, list)):
        if not isinstance(actual, (tuple, list)) or len(actual) != len(expected):
            return False
        return all(
            isinstance(value, (int, float))
            and abs(float(value) - float(target)) <= tolerance
            for value, target in zip(actual, expected, strict=True)
        )
    if isinstance(actual, bool) or not isinstance(actual, (int, float)):
        return False
    return abs(float(actual) - float(expected)) <= tolerance


def validate_rotating_wall_configuration(
    session: Any,
    preparation: RotatingWallPreparation,
    *,
    tolerance: float = 1.0e-9,
) -> RotatingWallValidationReport:
    """Read back and compare rotating/stationary wall settings.

    The function does not modify the solver. Missing settings and API read
    failures are returned as failed checks so callers receive a complete
    diagnostic report rather than a false success.
    """
    if not isinstance(preparation, RotatingWallPreparation):
        raise TypeError("preparation must be a RotatingWallPreparation instance")
    if (
        isinstance(tolerance, bool)
        or not isinstance(tolerance, (int, float))
        or tolerance < 0.0
    ):
        raise ValueError("tolerance must be finite and non-negative")
    from math import isfinite

    if not isfinite(tolerance):
        raise ValueError("tolerance must be finite and non-negative")

    client = session.client
    walls = client.settings.setup.boundary_conditions.wall
    available = _zone_names(walls)
    required = {
        preparation.rotating_wall_zone_name,
        preparation.stationary_wall_zone_name,
    }
    missing = sorted(required - available)
    if missing:
        return RotatingWallValidationReport(
            checks=(
                RotatingWallValidationCheck(
                    name="wall_zone_inventory",
                    expected=", ".join(sorted(required)),
                    actual="Missing: " + ", ".join(missing),
                    passed=False,
                ),
            )
        )

    rotor = walls[preparation.rotating_wall_zone_name].momentum
    housing = walls[preparation.stationary_wall_zone_name].momentum
    expected_settings = (
        ("rotor.wall_motion", rotor.wall_motion, "Moving Wall"),
        ("rotor.relative", rotor.relative, False),
        ("rotor.velocity_spec", rotor.velocity_spec, "Rotational"),
        (
            "rotor.rotation_speed_rad_s",
            rotor.rotation_speed.value,
            preparation.angular_velocity_rad_s,
        ),
        (
            "rotor.rotation_axis_origin_m",
            rotor.rotation_axis_origin,
            preparation.rotation_axis_origin_m,
        ),
        (
            "rotor.rotation_axis_direction",
            rotor.rotation_axis_direction,
            preparation.rotation_axis_unit_vector,
        ),
        ("housing.wall_motion", housing.wall_motion, "Stationary Wall"),
    )
    checks: list[RotatingWallValidationCheck] = []
    for name, setting, expected in expected_settings:
        try:
            actual = _read_setting(setting)
            passed = _matches(actual, expected, float(tolerance))
            checks.append(
                RotatingWallValidationCheck(
                    name=name,
                    expected=repr(expected),
                    actual=repr(actual),
                    passed=passed,
                )
            )
        except Exception as exc:
            checks.append(
                RotatingWallValidationCheck(
                    name=name,
                    expected=repr(expected),
                    actual=f"{type(exc).__name__}: {exc}",
                    passed=False,
                )
            )
    return RotatingWallValidationReport(checks=tuple(checks))
