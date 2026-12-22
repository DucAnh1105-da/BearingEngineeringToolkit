import pytest

from bearing_toolkit.simulation.laminar_pipe import LaminarPipeCFDResult
from bearing_toolkit.simulation.laminar_pipe_validation import (
    LaminarPipeAcceptanceCriteria,
    assess_laminar_pipe_result,
)


@pytest.fixture
def result() -> LaminarPipeCFDResult:
    return LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=100.0,
        outlet_absolute_pressure_pa=0.0,
        cfd_pressure_drop_pa=100.0,
        analytical_pressure_drop_pa=99.0,
        relative_error_percent=1.010101,
        mean_velocity_m_s=0.01,
        reynolds_number=2.0,
        iterations=300,
        residual_iterations=300,
        final_residuals=(("continuity", 1.0e-7), ("x-velocity", 2.0e-7)),
    )


def test_accepts_result_within_both_limits(result: LaminarPipeCFDResult) -> None:
    report = assess_laminar_pipe_result(result)
    assert report.accepted
    assert report.residuals_converged
    assert report.pressure_error_acceptable
    assert report.maximum_final_residual == pytest.approx(2.0e-7)


def test_rejects_residuals_above_limit(result: LaminarPipeCFDResult) -> None:
    poor = LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=result.inlet_absolute_pressure_pa,
        outlet_absolute_pressure_pa=result.outlet_absolute_pressure_pa,
        cfd_pressure_drop_pa=result.cfd_pressure_drop_pa,
        analytical_pressure_drop_pa=result.analytical_pressure_drop_pa,
        relative_error_percent=result.relative_error_percent,
        mean_velocity_m_s=result.mean_velocity_m_s,
        reynolds_number=result.reynolds_number,
        iterations=result.iterations,
        residual_iterations=result.residual_iterations,
        final_residuals=(("continuity", 1.0e-2),),
    )
    report = assess_laminar_pipe_result(poor)
    assert not report.accepted
    assert not report.residuals_converged


def test_rejects_pressure_error_above_limit(result: LaminarPipeCFDResult) -> None:
    poor = LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=100.0,
        outlet_absolute_pressure_pa=0.0,
        cfd_pressure_drop_pa=100.0,
        analytical_pressure_drop_pa=80.0,
        relative_error_percent=25.0,
        mean_velocity_m_s=0.01,
        reynolds_number=2.0,
        iterations=300,
        residual_iterations=300,
        final_residuals=(("continuity", 1.0e-7),),
    )
    report = assess_laminar_pipe_result(poor)
    assert report.residuals_converged
    assert not report.pressure_error_acceptable
    assert not report.accepted


@pytest.mark.parametrize("value", [0.0, -1.0, float("inf"), float("nan"), True])
def test_rejects_invalid_criteria(value: float) -> None:
    with pytest.raises(ValueError):
        LaminarPipeAcceptanceCriteria(residual_tolerance=value)


def test_rejects_missing_residuals(result: LaminarPipeCFDResult) -> None:
    empty = LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=result.inlet_absolute_pressure_pa,
        outlet_absolute_pressure_pa=result.outlet_absolute_pressure_pa,
        cfd_pressure_drop_pa=result.cfd_pressure_drop_pa,
        analytical_pressure_drop_pa=result.analytical_pressure_drop_pa,
        relative_error_percent=result.relative_error_percent,
        mean_velocity_m_s=result.mean_velocity_m_s,
        reynolds_number=result.reynolds_number,
        iterations=result.iterations,
        residual_iterations=result.residual_iterations,
        final_residuals=(),
    )
    with pytest.raises(ValueError, match="at least one"):
        assess_laminar_pipe_result(empty)
