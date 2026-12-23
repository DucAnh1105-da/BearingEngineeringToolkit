# SPDX-License-Identifier: Apache-2.0
"""Lumped transient thermal response of a lubricant inventory."""

from dataclasses import dataclass
from math import exp, isfinite

from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel


@dataclass(frozen=True, slots=True)
class LubricantThermalTimePoint:
    """Oil thermal state at one time coordinate."""

    time_s: float
    temperature_k: float
    kinematic_viscosity_m2_s: float
    dynamic_viscosity_pa_s: float
    density_kg_m3: float


@dataclass(frozen=True, slots=True)
class LubricantTransientThermalResult:
    """Time history from a lumped-capacitance oil thermal model."""

    points: tuple[LubricantThermalTimePoint, ...]
    oil_mass_kg: float
    heat_capacity_j_kgk: float
    thermal_conductance_w_k: float
    heat_input_w: float
    time_step_s: float
    assumptions: tuple[str, ...]


def _finite(name: str, value: float) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        raise ValueError(f"{name} must be finite")


def _positive(name: str, value: float) -> None:
    _finite(name, value)
    if value <= 0.0:
        raise ValueError(f"{name} must be positive")


def simulate_lubricant_transient_temperature(
    lubricant_model: LubricantTemperatureModel,
    initial_temperature_k: float,
    ambient_temperature_k: float,
    oil_mass_kg: float,
    heat_input_w: float,
    thermal_conductance_w_k: float,
    duration_s: float,
    time_step_s: float,
) -> LubricantTransientThermalResult:
    """Integrate a lumped oil energy balance with exact constant-input time steps.

    The ODE is m*cp*dT/dt = P_in - UA*(T - T_ambient). For each time step,
    the constant-coefficient equation is advanced analytically, avoiding the
    conditional stability restriction of explicit Euler. Temperature-dependent
    viscosity and density are sampled at every returned time point.

    The model assumes a well-mixed oil inventory, constant oil mass and heat
    capacity, constant ambient temperature and thermal conductance, and a
    prescribed constant heat input. It excludes spatial gradients, flow
    residence-time effects, temperature-dependent cp/UA, and phase change.
    """
    if not isinstance(lubricant_model, LubricantTemperatureModel):
        raise TypeError("lubricant_model must be a LubricantTemperatureModel")
    for name, value in (
        ("initial_temperature_k", initial_temperature_k),
        ("ambient_temperature_k", ambient_temperature_k),
        ("oil_mass_kg", oil_mass_kg),
        ("duration_s", duration_s),
        ("time_step_s", time_step_s),
    ):
        _positive(name, value)
    _finite("heat_input_w", heat_input_w)
    _finite("thermal_conductance_w_k", thermal_conductance_w_k)
    if thermal_conductance_w_k < 0.0:
        raise ValueError("thermal_conductance_w_k must be non-negative")
    if duration_s < time_step_s:
        raise ValueError("duration_s must be at least one time_step_s")

    low_k = lubricant_model.low_temperature_c + 273.15
    high_k = lubricant_model.high_temperature_c + 273.15
    for name, value in (
        ("initial_temperature_k", initial_temperature_k),
        ("ambient_temperature_k", ambient_temperature_k),
    ):
        if not low_k <= value <= high_k:
            raise ValueError(f"{name} is outside lubricant viscosity data range")

    cp = lubricant_model.base_properties.specific_heat_j_kgk
    heat_capacity = oil_mass_kg * cp
    step_count = int(duration_s // time_step_s)
    remainder = duration_s - step_count * time_step_s
    step_sizes = [time_step_s] * step_count
    if remainder > 1.0e-12 * max(duration_s, 1.0):
        step_sizes.append(remainder)

    temperature_k = float(initial_temperature_k)
    time_s = 0.0
    points: list[LubricantThermalTimePoint] = []

    def append_state() -> None:
        state = lubricant_model.evaluate(temperature_k - 273.15)
        points.append(
            LubricantThermalTimePoint(
                time_s=time_s,
                temperature_k=temperature_k,
                kinematic_viscosity_m2_s=state.kinematic_viscosity_m2_s,
                dynamic_viscosity_pa_s=state.dynamic_viscosity_pa_s,
                density_kg_m3=state.density_kg_m3,
            )
        )

    append_state()
    for step in step_sizes:
        if thermal_conductance_w_k == 0.0:
            temperature_k += heat_input_w * step / heat_capacity
        else:
            decay = exp(-thermal_conductance_w_k * step / heat_capacity)
            equilibrium_temperature = (
                ambient_temperature_k + heat_input_w / thermal_conductance_w_k
            )
            temperature_k = equilibrium_temperature + (
                temperature_k - equilibrium_temperature
            ) * decay
        time_s += step
        if not low_k <= temperature_k <= high_k:
            raise ValueError(
                "transient temperature left lubricant viscosity data range at "
                f"t={time_s:g} s: T={temperature_k - 273.15:g} °C"
            )
        append_state()

    return LubricantTransientThermalResult(
        points=tuple(points),
        oil_mass_kg=float(oil_mass_kg),
        heat_capacity_j_kgk=cp,
        thermal_conductance_w_k=float(thermal_conductance_w_k),
        heat_input_w=float(heat_input_w),
        time_step_s=float(time_step_s),
        assumptions=(
            "well-mixed lumped oil inventory",
            "constant oil mass and specific heat",
            "constant thermal conductance",
            "constant ambient temperature",
            "constant prescribed heat input",
            "temperature-dependent viscosity and density",
        ),
    )
