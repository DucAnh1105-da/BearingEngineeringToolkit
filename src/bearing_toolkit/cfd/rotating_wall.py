"""Preparation and narrow-gap estimates for rotating-wall oil-film CFD cases."""

from dataclasses import asdict, dataclass
from math import isfinite, sqrt, tau
from typing import Any

from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel


@dataclass(frozen=True, slots=True)
class RotatingWallCaseConfig:
    """Geometry, kinematics, and oil state for a concentric rotating-wall gap."""

    lubricant_model: LubricantTemperatureModel
    lubricant_temperature_k: float
    inner_radius_m: float
    radial_gap_m: float
    axial_length_m: float
    angular_velocity_rad_s: float
    rotating_wall_zone_name: str = "rotor-wall"
    stationary_wall_zone_name: str = "housing-wall"
    rotation_axis: tuple[float, float, float] = (0.0, 0.0, 1.0)
    rotation_axis_origin_m: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self) -> None:
        if not isinstance(self.lubricant_model, LubricantTemperatureModel):
            raise TypeError("lubricant_model must be a LubricantTemperatureModel")
        for name in (
            "lubricant_temperature_k",
            "inner_radius_m",
            "radial_gap_m",
            "axial_length_m",
        ):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{name} must be finite and positive")
        if (
            isinstance(self.angular_velocity_rad_s, bool)
            or not isinstance(self.angular_velocity_rad_s, (int, float))
            or not isfinite(self.angular_velocity_rad_s)
        ):
            raise ValueError("angular_velocity_rad_s must be finite")
        for name in ("rotating_wall_zone_name", "stationary_wall_zone_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must not be empty")
        if self.rotating_wall_zone_name == self.stationary_wall_zone_name:
            raise ValueError("rotating and stationary wall zone names must differ")
        for name, vector in (
            ("rotation_axis", self.rotation_axis),
            ("rotation_axis_origin_m", self.rotation_axis_origin_m),
        ):
            if not isinstance(vector, tuple) or len(vector) != 3:
                raise ValueError(f"{name} must be a three-component tuple")
            for value in vector:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not isfinite(value)
                ):
                    raise ValueError(f"{name} components must be finite")
        if sqrt(sum(value * value for value in self.rotation_axis)) <= 0.0:
            raise ValueError("rotation_axis must have non-zero magnitude")
        low_k = self.lubricant_model.low_temperature_c + 273.15
        high_k = self.lubricant_model.high_temperature_c + 273.15
        if not low_k <= self.lubricant_temperature_k <= high_k:
            raise ValueError(
                "lubricant_temperature_k is outside lubricant viscosity data range"
            )


@dataclass(frozen=True, slots=True)
class RotatingWallPreparation:
    """Derived narrow-gap estimates and solver setup requirements."""

    lubricant_temperature_k: float
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    kinematic_viscosity_m2_s: float
    rotor_surface_speed_m_s: float
    gap_reynolds_number: float
    nominal_shear_rate_per_s: float
    nominal_wall_shear_stress_pa: float
    viscous_heat_flux_w_m2: float
    rotor_wetted_area_m2: float
    estimated_viscous_torque_nm: float
    estimated_viscous_dissipation_w: float
    angular_velocity_rad_s: float
    rotation_axis_unit_vector: tuple[float, float, float]
    rotation_axis_origin_m: tuple[float, float, float]
    rotating_wall_zone_name: str
    stationary_wall_zone_name: str
    fluent_setup_requirements: tuple[str, ...]
    assumptions: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible case-preparation record."""
        return asdict(self)


def prepare_rotating_wall_case(
    config: RotatingWallCaseConfig,
) -> RotatingWallPreparation:
    """Calculate narrow-gap Couette estimates and a Fluent setup checklist.

    This function prepares inputs only; it does not connect to or modify
    Ansys Fluent. The analytical estimate assumes concentric cylinders, a
    narrow uniform radial gap, a rotating inner wall, a stationary outer wall,
    Newtonian oil, and laminar linear Couette shear across the gap.
    """
    if not isinstance(config, RotatingWallCaseConfig):
        raise TypeError("config must be a RotatingWallCaseConfig instance")
    state = config.lubricant_model.evaluate(
        config.lubricant_temperature_k - 273.15
    )
    surface_speed = abs(config.angular_velocity_rad_s) * config.inner_radius_m
    shear_rate = surface_speed / config.radial_gap_m
    shear_stress = state.dynamic_viscosity_pa_s * shear_rate
    heat_flux = shear_stress * surface_speed
    area = tau * config.inner_radius_m * config.axial_length_m
    heat_rate = heat_flux * area
    torque = (
        shear_stress
        * area
        * config.inner_radius_m
    )
    reynolds = (
        state.density_kg_m3
        * surface_speed
        * config.radial_gap_m
        / state.dynamic_viscosity_pa_s
    )
    axis_magnitude = sqrt(sum(value * value for value in config.rotation_axis))
    axis = tuple(value / axis_magnitude for value in config.rotation_axis)

    return RotatingWallPreparation(
        lubricant_temperature_k=config.lubricant_temperature_k,
        density_kg_m3=state.density_kg_m3,
        dynamic_viscosity_pa_s=state.dynamic_viscosity_pa_s,
        kinematic_viscosity_m2_s=state.kinematic_viscosity_m2_s,
        rotor_surface_speed_m_s=surface_speed,
        gap_reynolds_number=reynolds,
        nominal_shear_rate_per_s=shear_rate,
        nominal_wall_shear_stress_pa=shear_stress,
        viscous_heat_flux_w_m2=heat_flux,
        rotor_wetted_area_m2=area,
        estimated_viscous_torque_nm=torque,
        estimated_viscous_dissipation_w=heat_rate,
        angular_velocity_rad_s=float(config.angular_velocity_rad_s),
        rotation_axis_unit_vector=axis,
        rotation_axis_origin_m=config.rotation_axis_origin_m,
        rotating_wall_zone_name=config.rotating_wall_zone_name,
        stationary_wall_zone_name=config.stationary_wall_zone_name,
        fluent_setup_requirements=(
            "Assign the rotating-wall condition to the rotating wall zone.",
            "Set angular velocity about the supplied axis and axis origin.",
            "Keep the stationary housing wall at zero wall velocity.",
            "Confirm absolute or relative wall motion matches the chosen reference frame.",
            "Enable the energy equation before interpreting viscous heating.",
            "Inspect mesh resolution and quality across the radial clearance.",
            "Compare solved rotor torque with the Couette estimate and check heat balance.",
        ),
        assumptions=(
            "concentric cylindrical walls",
            "narrow uniform radial clearance",
            "inner cylinder rotates and outer cylinder is stationary",
            "Newtonian lubricant with properties evaluated at one temperature",
            "linear laminar Couette velocity profile across the gap",
            "no pressure-driven flow, eccentricity, end effects, or axial leakage",
            "viscous dissipation estimate excludes other heat sources and losses",
        ),
    )
