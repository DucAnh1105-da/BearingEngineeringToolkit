# SPDX-License-Identifier: Apache-2.0
"""Independent solver-convergence and mass-balance screening utilities."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class SolverConvergenceCriteria:
    """Project screening limits; justify values for each CFD application."""

    residual_tolerance: float = 1.0e-5
    pressure_stability_percent: float = 0.5
    mass_imbalance_percent: float = 1.0
    pressure_window: int = 10

    def __post_init__(self) -> None:
        for name in (
            "residual_tolerance",
            "pressure_stability_percent",
            "mass_imbalance_percent",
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
            isinstance(self.pressure_window, bool)
            or not isinstance(self.pressure_window, int)
            or self.pressure_window < 2
        ):
            raise ValueError("pressure_window must be an integer of at least 2")


@dataclass(frozen=True, slots=True)
class SolverConvergenceReport:
    """Separate residual, pressure-monitor, and mass-balance screening."""

    residuals_converged: bool
    pressure_stable: bool
    mass_balance_acceptable: bool
    maximum_final_residual: float
    pressure_variation_percent: float
    mass_imbalance_percent: float
    accepted: bool
    messages: tuple[str, ...]


def assess_solver_convergence(
    residual_history: Mapping[str, Sequence[float]],
    pressure_drop_history_pa: Sequence[float],
    inlet_mass_flow_kg_s: float,
    outlet_mass_flow_kg_s: float,
    criteria: SolverConvergenceCriteria = SolverConvergenceCriteria(),
) -> SolverConvergenceReport:
    """Assess final residuals, pressure plateau, and inlet/outlet mass balance.

    Residual histories must contain at least one finite non-negative value per
    equation and share a common iteration count. Pressure stability is measured
    as the range over the final configured window divided by its mean absolute
    pressure drop. Outlet mass flow is expected to have the opposite sign to
    inlet mass flow under Fluent's outward-normal convention.
    """
    if not isinstance(criteria, SolverConvergenceCriteria):
        raise TypeError("criteria must be a SolverConvergenceCriteria instance")
    if not isinstance(residual_history, Mapping) or not residual_history:
        raise ValueError("residual_history must be a non-empty mapping")

    lengths: set[int] = set()
    final_values: list[float] = []
    for name, values in residual_history.items():
        if not isinstance(name, str) or not name:
            raise ValueError("residual names must be non-empty strings")
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            raise TypeError("each residual history must be a numeric sequence")
        if not values:
            raise ValueError(f"residual history {name!r} is empty")
        lengths.add(len(values))
        for value in values:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0.0
            ):
                raise ValueError(f"residual history {name!r} contains invalid data")
        final_values.append(float(values[-1]))
    if len(lengths) != 1:
        raise ValueError("all residual histories must have equal lengths")

    if (
        not isinstance(pressure_drop_history_pa, Sequence)
        or isinstance(pressure_drop_history_pa, (str, bytes))
    ):
        raise TypeError("pressure_drop_history_pa must be a numeric sequence")
    if len(pressure_drop_history_pa) < criteria.pressure_window:
        raise ValueError("pressure history is shorter than pressure_window")
    for value in pressure_drop_history_pa:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0.0
        ):
            raise ValueError("pressure history must contain finite positive values")

    for name, value in (
        ("inlet_mass_flow_kg_s", inlet_mass_flow_kg_s),
        ("outlet_mass_flow_kg_s", outlet_mass_flow_kg_s),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
        ):
            raise ValueError(f"{name} must be finite")

    window = [float(v) for v in pressure_drop_history_pa[-criteria.pressure_window :]]
    mean_pressure = sum(window) / len(window)
    pressure_variation = (max(window) - min(window)) / abs(mean_pressure) * 100.0
    inlet = abs(float(inlet_mass_flow_kg_s))
    outlet = abs(float(outlet_mass_flow_kg_s))
    denominator = max(inlet, outlet)
    if denominator == 0.0:
        raise ValueError("inlet and outlet mass flow rates cannot both be zero")
    mass_imbalance = abs(inlet - outlet) / denominator * 100.0

    maximum_residual = max(final_values)
    residuals_converged = maximum_residual <= criteria.residual_tolerance
    pressure_stable = pressure_variation <= criteria.pressure_stability_percent
    mass_ok = mass_imbalance <= criteria.mass_imbalance_percent
    messages: list[str] = []
    if not residuals_converged:
        messages.append("Final residuals exceed the configured tolerance.")
    if not pressure_stable:
        messages.append("Pressure drop has not reached the configured plateau.")
    if not mass_ok:
        messages.append("Inlet/outlet mass-flow imbalance exceeds the configured limit.")
    if residuals_converged and pressure_stable and mass_ok:
        messages.append("All numerical screening criteria are satisfied.")
    return SolverConvergenceReport(
        residuals_converged=residuals_converged,
        pressure_stable=pressure_stable,
        mass_balance_acceptable=mass_ok,
        maximum_final_residual=maximum_residual,
        pressure_variation_percent=pressure_variation,
        mass_imbalance_percent=mass_imbalance,
        accepted=residuals_converged and pressure_stable and mass_ok,
        messages=tuple(messages),
    )
