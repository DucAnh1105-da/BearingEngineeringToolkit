# SPDX-License-Identifier: Apache-2.0
"""One-dimensional steady radial thermal resistance model for a cylindrical wall."""

from dataclasses import dataclass
from math import isfinite, log, pi


@dataclass(frozen=True, slots=True)
class CylindricalWallThermalResult:
    """Thermal resistances and temperatures for a cylindrical wall."""

    inner_convection_resistance_k_w: float
    wall_conduction_resistance_k_w: float
    outer_convection_resistance_k_w: float
    total_resistance_k_w: float
    heat_transfer_w: float
    inner_wall_surface_temperature_k: float
    outer_wall_surface_temperature_k: float


def calculate_cylindrical_wall_heat_transfer(
    inner_radius_m: float,
    outer_radius_m: float,
    length_m: float,
    thermal_conductivity_w_mk: float,
    inner_convection_coefficient_w_m2k: float,
    outer_convection_coefficient_w_m2k: float,
    inner_fluid_temperature_k: float,
    outer_fluid_temperature_k: float,
) -> CylindricalWallThermalResult:
    """Calculate steady radial heat transfer through a cylindrical wall.

    Positive heat_transfer_w denotes heat flowing from the inner fluid to the
    outer fluid. The model neglects axial conduction, radiation, contact
    resistance, temperature-dependent properties, and internal heat generation.
    """
    positive_inputs = {
        "inner_radius_m": inner_radius_m,
        "outer_radius_m": outer_radius_m,
        "length_m": length_m,
        "thermal_conductivity_w_mk": thermal_conductivity_w_mk,
        "inner_convection_coefficient_w_m2k": inner_convection_coefficient_w_m2k,
        "outer_convection_coefficient_w_m2k": outer_convection_coefficient_w_m2k,
        "inner_fluid_temperature_k": inner_fluid_temperature_k,
        "outer_fluid_temperature_k": outer_fluid_temperature_k,
    }
    for name, value in positive_inputs.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0.0
        ):
            raise ValueError(f"{name} must be a finite positive value")

    if outer_radius_m <= inner_radius_m:
        raise ValueError("outer_radius_m must be greater than inner_radius_m")

    inner_area = 2.0 * pi * inner_radius_m * length_m
    outer_area = 2.0 * pi * outer_radius_m * length_m
    inner_resistance = 1.0 / (
        inner_convection_coefficient_w_m2k * inner_area
    )
    conduction_resistance = log(outer_radius_m / inner_radius_m) / (
        2.0 * pi * thermal_conductivity_w_mk * length_m
    )
    outer_resistance = 1.0 / (
        outer_convection_coefficient_w_m2k * outer_area
    )
    total_resistance = (
        inner_resistance + conduction_resistance + outer_resistance
    )
    heat_transfer = (
        inner_fluid_temperature_k - outer_fluid_temperature_k
    ) / total_resistance
    inner_surface_temperature = (
        inner_fluid_temperature_k - heat_transfer * inner_resistance
    )
    outer_surface_temperature = (
        outer_fluid_temperature_k + heat_transfer * outer_resistance
    )

    return CylindricalWallThermalResult(
        inner_convection_resistance_k_w=inner_resistance,
        wall_conduction_resistance_k_w=conduction_resistance,
        outer_convection_resistance_k_w=outer_resistance,
        total_resistance_k_w=total_resistance,
        heat_transfer_w=heat_transfer,
        inner_wall_surface_temperature_k=inner_surface_temperature,
        outer_wall_surface_temperature_k=outer_surface_temperature,
    )
