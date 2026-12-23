# SPDX-License-Identifier: Apache-2.0
"""Steady thermo-hydraulic coupling for a laminar oil passage."""

from dataclasses import dataclass
from math import exp, isfinite, log, pi

from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel


@dataclass(frozen=True, slots=True)
class ThermoHydraulicPipeResult:
    """Converged bulk thermal and hydraulic state for a circular oil passage."""

    inlet_temperature_k: float
    outlet_temperature_k: float
    mean_temperature_k: float
    ambient_temperature_k: float
    mass_flow_rate_kg_s: float
    reynolds_number: float
    pressure_drop_pa: float
    wall_shear_stress_pa: float
    inner_heat_transfer_coefficient_w_m2k: float
    overall_thermal_conductance_w_k: float
    heat_transfer_w: float
    energy_balance_residual_w: float
    iterations: int
    converged: bool


def _positive(name: str, value: float) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{name} must be finite and positive")


def calculate_thermo_hydraulic_pipe_state(
    lubricant_model: LubricantTemperatureModel,
    inlet_temperature_k: float,
    ambient_temperature_k: float,
    volumetric_flow_rate_m3_s: float,
    inner_diameter_m: float,
    length_m: float,
    wall_outer_diameter_m: float,
    wall_thermal_conductivity_w_mk: float,
    outer_convection_coefficient_w_m2k: float,
    *,
    laminar_reynolds_limit: float = 2300.0,
    temperature_tolerance_k: float = 1.0e-7,
    max_iterations: int = 100,
) -> ThermoHydraulicPipeResult:
    """Solve steady plug-flow energy balance with temperature-dependent oil viscosity.

    The inner convection coefficient uses Nu=3.66 (fully developed laminar
    circular-tube flow with constant wall temperature). Cylindrical wall
    conduction and external convection are included in series. Bulk oil
    properties are evaluated at the arithmetic mean of inlet and outlet
    temperatures and iterated to consistency.

    The model assumes constant heat capacity and thermal conductivity, a
    constant ambient temperature, Newtonian oil, steady incompressible flow,
    and a straight circular tube. It excludes axial wall conduction, viscous
    dissipation, entrance effects, fittings, radiation, and conjugate CFD.
    """
    if not isinstance(lubricant_model, LubricantTemperatureModel):
        raise TypeError("lubricant_model must be a LubricantTemperatureModel")
    for name, value in (
        ("inlet_temperature_k", inlet_temperature_k),
        ("ambient_temperature_k", ambient_temperature_k),
        ("volumetric_flow_rate_m3_s", volumetric_flow_rate_m3_s),
        ("inner_diameter_m", inner_diameter_m),
        ("length_m", length_m),
        ("wall_outer_diameter_m", wall_outer_diameter_m),
        ("wall_thermal_conductivity_w_mk", wall_thermal_conductivity_w_mk),
        ("outer_convection_coefficient_w_m2k", outer_convection_coefficient_w_m2k),
        ("laminar_reynolds_limit", laminar_reynolds_limit),
        ("temperature_tolerance_k", temperature_tolerance_k),
    ):
        _positive(name, value)
    if wall_outer_diameter_m <= inner_diameter_m:
        raise ValueError(
            "wall_outer_diameter_m must exceed inner_diameter_m"
        )
    if (
        isinstance(max_iterations, bool)
        or not isinstance(max_iterations, int)
        or max_iterations < 1
    ):
        raise ValueError("max_iterations must be a positive integer")

    low_k = lubricant_model.low_temperature_c + 273.15
    high_k = lubricant_model.high_temperature_c + 273.15
    if not low_k <= inlet_temperature_k <= high_k:
        raise ValueError("inlet temperature is outside lubricant viscosity data range")
    if not low_k <= ambient_temperature_k <= high_k:
        raise ValueError("ambient temperature is outside lubricant viscosity data range")

    inner_radius = inner_diameter_m / 2.0
    outer_radius = wall_outer_diameter_m / 2.0
    wall_area_inner = 2.0 * pi * inner_radius * length_m
    wall_area_outer = 2.0 * pi * outer_radius * length_m
    cp = lubricant_model.base_properties.specific_heat_j_kgk
    fluid_k = lubricant_model.base_properties.thermal_conductivity_w_mk
    nusselt = 3.66
    inner_h = nusselt * fluid_k / inner_diameter_m
    inner_resistance = 1.0 / (inner_h * wall_area_inner)
    wall_resistance = log(outer_radius / inner_radius) / (
        2.0 * pi * wall_thermal_conductivity_w_mk * length_m
    )
    outer_resistance = 1.0 / (
        outer_convection_coefficient_w_m2k * wall_area_outer
    )
    overall_conductance = 1.0 / (
        inner_resistance + wall_resistance + outer_resistance
    )

    outlet_k = inlet_temperature_k
    converged = False
    final_state = None
    final_reynolds = 0.0
    final_mass_flow = 0.0
    final_dp = 0.0
    final_shear = 0.0
    final_heat = 0.0
    iterations = 0

    for iteration in range(1, max_iterations + 1):
        iterations = iteration
        mean_k = 0.5 * (inlet_temperature_k + outlet_k)
        oil = lubricant_model.lubricant_properties_at(mean_k - 273.15)
        area = pi * inner_diameter_m**2 / 4.0
        velocity = volumetric_flow_rate_m3_s / area
        reynolds = (
            oil.density_kg_m3 * velocity * inner_diameter_m
            / oil.dynamic_viscosity_pa_s
        )
        if reynolds >= laminar_reynolds_limit:
            raise ValueError(
                "operating point is outside the configured laminar range: "
                f"Re={reynolds:.6g}, limit={laminar_reynolds_limit:.6g}"
            )
        mass_flow = oil.density_kg_m3 * volumetric_flow_rate_m3_s
        heat_capacity_rate = mass_flow * cp
        target_outlet = ambient_temperature_k + (
            inlet_temperature_k - ambient_temperature_k
        ) * exp(-overall_conductance / heat_capacity_rate)
        final_state = oil
        final_reynolds = reynolds
        final_mass_flow = mass_flow
        if abs(target_outlet - outlet_k) <= temperature_tolerance_k:
            outlet_k = target_outlet
            converged = True
            break
        outlet_k = target_outlet

    mean_k = 0.5 * (inlet_temperature_k + outlet_k)
    final_state = lubricant_model.lubricant_properties_at(mean_k - 273.15)
    area = pi * inner_diameter_m**2 / 4.0
    velocity = volumetric_flow_rate_m3_s / area
    final_reynolds = (
        final_state.density_kg_m3 * velocity * inner_diameter_m
        / final_state.dynamic_viscosity_pa_s
    )
    if final_reynolds >= laminar_reynolds_limit:
        raise ValueError(
            "converged mean-temperature state is outside the configured laminar range"
        )
    final_mass_flow = final_state.density_kg_m3 * volumetric_flow_rate_m3_s
    final_dp = (
        128.0 * final_state.dynamic_viscosity_pa_s * length_m
        * volumetric_flow_rate_m3_s / (pi * inner_diameter_m**4)
    )
    final_shear = final_dp * inner_diameter_m / (4.0 * length_m)
    inlet_delta = inlet_temperature_k - ambient_temperature_k
    outlet_delta = outlet_k - ambient_temperature_k
    if abs(inlet_delta) <= 1.0e-14 and abs(outlet_delta) <= 1.0e-14:
        log_mean_delta = 0.0
    elif abs(outlet_delta) <= 1.0e-14:
        log_mean_delta = 0.0
    elif abs(inlet_delta - outlet_delta) <= 1.0e-12 * max(
        abs(inlet_delta), abs(outlet_delta), 1.0
    ):
        log_mean_delta = 0.5 * (inlet_delta + outlet_delta)
    else:
        log_mean_delta = (inlet_delta - outlet_delta) / log(
            inlet_delta / outlet_delta
        )
    final_heat = overall_conductance * log_mean_delta
    energy_residual = (
        final_mass_flow * cp * (inlet_temperature_k - outlet_k) - final_heat
    )

    return ThermoHydraulicPipeResult(
        inlet_temperature_k=float(inlet_temperature_k),
        outlet_temperature_k=outlet_k,
        mean_temperature_k=mean_k,
        ambient_temperature_k=float(ambient_temperature_k),
        mass_flow_rate_kg_s=final_mass_flow,
        reynolds_number=final_reynolds,
        pressure_drop_pa=final_dp,
        wall_shear_stress_pa=final_shear,
        inner_heat_transfer_coefficient_w_m2k=inner_h,
        overall_thermal_conductance_w_k=overall_conductance,
        heat_transfer_w=final_heat,
        energy_balance_residual_w=energy_residual,
        iterations=iterations,
        converged=converged,
    )
