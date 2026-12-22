"""Read Fluent report monitors and assess solver convergence."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import Any

from bearing_toolkit.simulation.solver_convergence import (
    SolverConvergenceCriteria,
    SolverConvergenceReport,
    assess_solver_convergence,
)


@dataclass(frozen=True, slots=True)
class FluentSolverConvergenceAssessment:
    """Convergence result linked to the Fluent monitor sets that produced it."""

    iteration_count: int
    residual_monitor_set: str
    pressure_monitor_set: str
    inlet_mass_flow_monitor_set: str
    outlet_mass_flow_monitor_set: str
    report: SolverConvergenceReport


def _get_monitor_manager(session: Any) -> Any:
    """Return the monitor manager exposed by supported PyFluent sessions."""
    client = session.client
    manager = getattr(client, "monitors", None)
    if manager is None:
        manager = getattr(client, "monitors_manager", None)
    if manager is None:
        raise RuntimeError("The Fluent session does not expose a monitor manager")
    return manager


def _read_monitor_set(
    manager: Any,
    monitor_set_name: str,
) -> tuple[tuple[int, ...], dict[str, tuple[float, ...]]]:
    """Read one named monitor set and validate its numeric series."""
    names = manager.get_monitor_set_names()
    if monitor_set_name not in names:
        raise RuntimeError(
            f"Required Fluent monitor set {monitor_set_name!r} is unavailable; "
            f"available sets: {', '.join(sorted(names)) or '(none)'}"
        )
    iterations, raw_series = manager.get_monitor_set_data(
        monitor_set_name=monitor_set_name
    )
    try:
        iteration_values = tuple(iterations)
    except TypeError as exc:
        raise RuntimeError("Fluent monitor iteration data is not iterable") from exc
    if not isinstance(raw_series, Mapping) or not raw_series:
        raise RuntimeError(f"Fluent monitor set {monitor_set_name!r} has no data")
    if len(iteration_values) == 0:
        raise RuntimeError(
            f"Fluent monitor set {monitor_set_name!r} has no iteration data"
        )

    converted: dict[str, tuple[float, ...]] = {}
    for name, values in raw_series.items():
        if not isinstance(name, str) or not name:
            raise RuntimeError("Fluent monitor series names must be non-empty strings")
        if isinstance(values, (str, bytes)):
            raise RuntimeError(f"Fluent monitor series {name!r} is not numeric data")
        try:
            numeric = tuple(float(value) for value in values)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                f"Fluent monitor series {name!r} is not numeric data"
            ) from exc
        if not numeric or any(not isfinite(value) for value in numeric):
            raise RuntimeError(
                f"Fluent monitor series {name!r} contains empty or non-finite data"
            )
        converted[name] = numeric

    return tuple(int(value) for value in iteration_values), converted


def _select_series(
    monitor_set_name: str,
    series: Mapping[str, tuple[float, ...]],
    requested_name: str | None,
) -> tuple[str, tuple[float, ...]]:
    """Select an explicitly named series or require an unambiguous single one."""
    if requested_name is not None:
        if requested_name not in series:
            raise RuntimeError(
                f"Series {requested_name!r} is missing from monitor set "
                f"{monitor_set_name!r}"
            )
        return requested_name, series[requested_name]
    if len(series) != 1:
        raise RuntimeError(
            f"Monitor set {monitor_set_name!r} must contain exactly one series "
            "or an explicit series name must be supplied"
        )
    return next(iter(series.items()))


def assess_fluent_solver_convergence(
    session: Any,
    *,
    pressure_drop_monitor_set: str,
    inlet_mass_flow_monitor_set: str,
    outlet_mass_flow_monitor_set: str,
    residual_monitor_set: str = "residual",
    pressure_drop_series: str | None = None,
    inlet_mass_flow_series: str | None = None,
    outlet_mass_flow_series: str | None = None,
    criteria: SolverConvergenceCriteria | None = None,
) -> FluentSolverConvergenceAssessment:
    """Assess a solved Fluent session using pre-configured report monitor sets.

    Configure report plots/monitors in the Fluent case before calling this
    function. The pressure monitor must represent pressure drop (inlet minus
    outlet), and the two mass-flow monitors must represent the named boundary
    surfaces. Fluent's outward-normal convention commonly gives opposite signs
    for inlet and outlet; the assessment compares magnitudes.
    """
    selected_criteria = criteria or SolverConvergenceCriteria()
    if not isinstance(selected_criteria, SolverConvergenceCriteria):
        raise TypeError("criteria must be a SolverConvergenceCriteria instance")
    required_names = (
        residual_monitor_set,
        pressure_drop_monitor_set,
        inlet_mass_flow_monitor_set,
        outlet_mass_flow_monitor_set,
    )
    if any(not isinstance(name, str) or not name.strip() for name in required_names):
        raise ValueError("monitor set names must be non-empty strings")

    manager = _get_monitor_manager(session)
    residual_iterations, residuals = _read_monitor_set(
        manager, residual_monitor_set
    )
    pressure_iterations, pressure_data = _read_monitor_set(
        manager, pressure_drop_monitor_set
    )
    _, inlet_data = _read_monitor_set(manager, inlet_mass_flow_monitor_set)
    _, outlet_data = _read_monitor_set(manager, outlet_mass_flow_monitor_set)

    _, pressure_history = _select_series(
        pressure_drop_monitor_set, pressure_data, pressure_drop_series
    )
    _, inlet_history = _select_series(
        inlet_mass_flow_monitor_set, inlet_data, inlet_mass_flow_series
    )
    _, outlet_history = _select_series(
        outlet_mass_flow_monitor_set, outlet_data, outlet_mass_flow_series
    )

    if len(pressure_iterations) != len(pressure_history):
        raise RuntimeError("Pressure monitor iteration and value counts differ")
    report = assess_solver_convergence(
        residual_history=residuals,
        pressure_drop_history_pa=pressure_history,
        inlet_mass_flow_kg_s=inlet_history[-1],
        outlet_mass_flow_kg_s=outlet_history[-1],
        criteria=selected_criteria,
    )
    return FluentSolverConvergenceAssessment(
        iteration_count=residual_iterations[-1],
        residual_monitor_set=residual_monitor_set,
        pressure_monitor_set=pressure_drop_monitor_set,
        inlet_mass_flow_monitor_set=inlet_mass_flow_monitor_set,
        outlet_mass_flow_monitor_set=outlet_mass_flow_monitor_set,
        report=report,
    )
