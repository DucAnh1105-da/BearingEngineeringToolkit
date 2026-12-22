import pytest

from bearing_toolkit.simulation.solver_convergence import (
    SolverConvergenceCriteria,
    assess_solver_convergence,
)


def test_accepts_stable_residual_pressure_and_mass_balance() -> None:
    report = assess_solver_convergence(
        {"continuity": [1.0e-2, 1.0e-4, 1.0e-7],
         "x-velocity": [1.0e-2, 1.0e-4, 2.0e-7]},
        [100.0, 100.1, 99.9, 100.0],
        0.0100,
        -0.01002,
        SolverConvergenceCriteria(pressure_window=4),
    )
    assert report.accepted
    assert report.residuals_converged
    assert report.pressure_stable
    assert report.mass_balance_acceptable


def test_rejects_unstable_pressure_history() -> None:
    report = assess_solver_convergence(
        {"continuity": [1.0e-8, 1.0e-8]},
        [100.0, 110.0, 120.0],
        0.01,
        -0.01,
        SolverConvergenceCriteria(pressure_window=3),
    )
    assert not report.accepted
    assert not report.pressure_stable


def test_rejects_mass_imbalance() -> None:
    report = assess_solver_convergence(
        {"continuity": [1.0e-8]},
        [100.0, 100.0],
        0.01,
        -0.008,
        SolverConvergenceCriteria(pressure_window=2),
    )
    assert not report.mass_balance_acceptable
    assert report.mass_imbalance_percent == pytest.approx(20.0)


def test_rejects_different_residual_history_lengths() -> None:
    with pytest.raises(ValueError, match="equal lengths"):
        assess_solver_convergence(
            {"continuity": [1.0e-4], "x-velocity": [1.0e-4, 1.0e-5]},
            [100.0, 100.0],
            0.01,
            -0.01,
            SolverConvergenceCriteria(pressure_window=2),
        )


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf"), True])
def test_rejects_invalid_criteria(value: float) -> None:
    with pytest.raises(ValueError):
        SolverConvergenceCriteria(residual_tolerance=value)
