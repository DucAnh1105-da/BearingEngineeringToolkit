from types import SimpleNamespace

import pytest

from bearing_toolkit.simulation.fluent_convergence import (
    assess_fluent_solver_convergence,
)
from bearing_toolkit.simulation.solver_convergence import SolverConvergenceCriteria


class FakeMonitors:
    def __init__(self) -> None:
        self.data = {
            "residual": (
                [1, 2, 3, 4],
                {
                    "continuity": [1.0e-2, 1.0e-4, 1.0e-6, 1.0e-7],
                    "x-velocity": [1.0e-2, 1.0e-4, 1.0e-6, 2.0e-7],
                },
            ),
            "pressure-drop": (
                [1, 2, 3, 4],
                {"pressure-drop": [100.0, 100.1, 99.9, 100.0]},
            ),
            "mass-flow-inlet": ([1, 2, 3, 4], {"inlet-flow": [0.01] * 4}),
            "mass-flow-outlet": ([1, 2, 3, 4], {"outlet-flow": [-0.01002] * 4}),
        }

    def get_monitor_set_names(self) -> list[str]:
        return list(self.data)

    def get_monitor_set_data(self, monitor_set_name: str):
        return self.data[monitor_set_name]


def make_session(monitors: FakeMonitors | None = None):
    return SimpleNamespace(
        client=SimpleNamespace(monitors=monitors or FakeMonitors())
    )


def assess(session):
    return assess_fluent_solver_convergence(
        session,
        pressure_drop_monitor_set="pressure-drop",
        inlet_mass_flow_monitor_set="mass-flow-inlet",
        outlet_mass_flow_monitor_set="mass-flow-outlet",
        criteria=SolverConvergenceCriteria(pressure_window=4),
    )


def test_assesses_fluent_report_monitors() -> None:
    result = assess(make_session())
    assert result.iteration_count == 4
    assert result.report.accepted
    assert result.report.mass_imbalance_percent == pytest.approx(0.1996, rel=1e-3)


def test_missing_monitor_set_is_actionable() -> None:
    monitors = FakeMonitors()
    del monitors.data["pressure-drop"]
    with pytest.raises(RuntimeError, match="pressure-drop.*unavailable"):
        assess(make_session(monitors))


def test_ambiguous_monitor_requires_series_name() -> None:
    monitors = FakeMonitors()
    iterations, _ = monitors.data["pressure-drop"]
    monitors.data["pressure-drop"] = (
        iterations,
        {"one": [100.0] * 4, "two": [101.0] * 4},
    )
    with pytest.raises(RuntimeError, match="exactly one series"):
        assess(make_session(monitors))


def test_explicit_pressure_series_resolves_ambiguous_set() -> None:
    monitors = FakeMonitors()
    iterations, _ = monitors.data["pressure-drop"]
    monitors.data["pressure-drop"] = (
        iterations,
        {"dp": [100.0] * 4, "other": [101.0] * 4},
    )
    result = assess_fluent_solver_convergence(
        make_session(monitors),
        pressure_drop_monitor_set="pressure-drop",
        inlet_mass_flow_monitor_set="mass-flow-inlet",
        outlet_mass_flow_monitor_set="mass-flow-outlet",
        pressure_drop_series="dp",
        criteria=SolverConvergenceCriteria(pressure_window=4),
    )
    assert result.report.pressure_stable


def test_accepts_numpy_monitor_arrays() -> None:
    import numpy as np

    monitors = FakeMonitors()
    monitors.data = {
        name: (
            np.asarray(iterations),
            {key: np.asarray(values) for key, values in series.items()},
        )
        for name, (iterations, series) in monitors.data.items()
    }
    assert assess(make_session(monitors)).report.accepted



def test_derives_pressure_drop_from_inlet_and_outlet_monitors() -> None:
    monitors = FakeMonitors()
    monitors.data["pressure-inlet-rplot"] = (
        [1, 2, 3, 4],
        {"inlet-pressure": [210.0, 210.1, 209.9, 210.0]},
    )
    monitors.data["pressure-outlet-rplot"] = (
        [1, 2, 3, 4],
        {"outlet-pressure": [110.0, 110.0, 110.0, 110.0]},
    )
    result = assess_fluent_solver_convergence(
        make_session(monitors),
        inlet_mass_flow_monitor_set="mass-flow-inlet",
        outlet_mass_flow_monitor_set="mass-flow-outlet",
        pressure_inlet_monitor_set="pressure-inlet-rplot",
        pressure_outlet_monitor_set="pressure-outlet-rplot",
        criteria=SolverConvergenceCriteria(pressure_window=4),
    )
    assert result.report.pressure_stable
    assert result.pressure_monitor_set == (
        "derived:pressure-inlet-rplot-pressure-outlet-rplot"
    )


def test_rejects_mismatched_pressure_monitor_iteration_axes() -> None:
    monitors = FakeMonitors()
    monitors.data["pressure-inlet-rplot"] = (
        [1, 2, 3, 4],
        {"inlet-pressure": [210.0] * 4},
    )
    monitors.data["pressure-outlet-rplot"] = (
        [1, 2, 4, 5],
        {"outlet-pressure": [110.0] * 4},
    )
    with pytest.raises(RuntimeError, match="iteration axes do not match"):
        assess_fluent_solver_convergence(
            make_session(monitors),
            inlet_mass_flow_monitor_set="mass-flow-inlet",
            outlet_mass_flow_monitor_set="mass-flow-outlet",
            pressure_inlet_monitor_set="pressure-inlet-rplot",
            pressure_outlet_monitor_set="pressure-outlet-rplot",
            criteria=SolverConvergenceCriteria(pressure_window=4),
        )


def test_requires_both_pressure_surface_monitors() -> None:
    with pytest.raises(ValueError, match="provided together"):
        assess_fluent_solver_convergence(
            make_session(),
            inlet_mass_flow_monitor_set="mass-flow-inlet",
            outlet_mass_flow_monitor_set="mass-flow-outlet",
            pressure_inlet_monitor_set="pressure-inlet-rplot",
        )



def test_rejects_mass_flow_monitor_with_mismatched_iteration_axis() -> None:
    monitors = FakeMonitors()
    monitors.data["mass-flow-outlet"] = (
        [1, 2, 3, 5],
        {"outlet-flow": [-0.01002] * 4},
    )
    with pytest.raises(RuntimeError, match="iteration axes do not match"):
        assess(make_session(monitors))


def test_rejects_residual_and_pressure_iteration_axis_mismatch() -> None:
    monitors = FakeMonitors()
    monitors.data["residual"] = (
        [2, 3, 4, 5],
        {
            "continuity": [1.0e-2, 1.0e-4, 1.0e-6, 1.0e-7],
            "x-velocity": [1.0e-2, 1.0e-4, 1.0e-6, 2.0e-7],
        },
    )
    with pytest.raises(RuntimeError, match="iteration axes do not match"):
        assess(make_session(monitors))


def test_rejects_monitor_series_length_mismatch() -> None:
    monitors = FakeMonitors()
    monitors.data["mass-flow-inlet"] = (
        [1, 2, 3, 4],
        {"inlet-flow": [0.01] * 3},
    )
    with pytest.raises(RuntimeError, match="different number of values"):
        assess(make_session(monitors))
