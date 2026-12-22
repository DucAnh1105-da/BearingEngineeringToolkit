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
