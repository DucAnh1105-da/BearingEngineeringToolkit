# SPDX-License-Identifier: Apache-2.0
"""Post-solve convergence and analytical-verification assessment for pipe CFD."""

from dataclasses import dataclass
from math import isfinite

from bearing_toolkit.simulation.laminar_pipe import LaminarPipeCFDResult


@dataclass(frozen=True, slots=True)
class LaminarPipeAcceptanceCriteria:
    """Numerical acceptance limits; values are project screening criteria."""

    residual_tolerance: float = 1.0e-5
    max_pressure_error_percent: float = 5.0

    def __post_init__(self) -> None:
        for name, value in (
            ("residual_tolerance", self.residual_tolerance),
            ("max_pressure_error_percent", self.max_pressure_error_percent),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{name} must be finite and positive")


@dataclass(frozen=True, slots=True)
class LaminarPipeAcceptanceReport:
    """Separate numerical convergence from agreement with the analytical model."""

    residuals_converged: bool
    pressure_error_acceptable: bool
    accepted: bool
    maximum_final_residual: float
    pressure_error_percent: float
    criteria: LaminarPipeAcceptanceCriteria
    messages: tuple[str, ...]


def assess_laminar_pipe_result(
    result: LaminarPipeCFDResult,
    criteria: LaminarPipeAcceptanceCriteria = LaminarPipeAcceptanceCriteria(),
) -> LaminarPipeAcceptanceReport:
    """Assess final residuals and pressure-drop agreement using explicit limits.

    Passing this screening assessment is not a substitute for mesh-independence,
    mass-balance, discretization-error, or live-solver verification.
    """
    if not isinstance(result, LaminarPipeCFDResult):
        raise TypeError("result must be a LaminarPipeCFDResult instance")
    if not isinstance(criteria, LaminarPipeAcceptanceCriteria):
        raise TypeError("criteria must be a LaminarPipeAcceptanceCriteria instance")
    if not result.final_residuals:
        raise ValueError("result must contain at least one final residual")

    residual_values: list[float] = []
    for name, value in result.final_residuals:
        if (
            not isinstance(name, str)
            or not name
            or isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value < 0.0
        ):
            raise ValueError("result contains an invalid final residual")
        residual_values.append(float(value))

    error = result.relative_error_percent
    if (
        isinstance(error, bool)
        or not isinstance(error, (int, float))
        or not isfinite(error)
        or error < 0.0
    ):
        raise ValueError("result contains an invalid pressure error")

    maximum_residual = max(residual_values)
    residuals_converged = maximum_residual <= criteria.residual_tolerance
    pressure_error_acceptable = error <= criteria.max_pressure_error_percent
    messages: list[str] = []
    if not residuals_converged:
        messages.append(
            "Final residuals exceed the configured residual tolerance."
        )
    if not pressure_error_acceptable:
        messages.append(
            "CFD pressure drop differs from the analytical reference by more "
            "than the configured limit."
        )
    if residuals_converged and pressure_error_acceptable:
        messages.append(
            "Residual and analytical pressure screening criteria are satisfied; "
            "additional verification is still required."
        )

    return LaminarPipeAcceptanceReport(
        residuals_converged=residuals_converged,
        pressure_error_acceptable=pressure_error_acceptable,
        accepted=residuals_converged and pressure_error_acceptable,
        maximum_final_residual=maximum_residual,
        pressure_error_percent=float(error),
        criteria=criteria,
        messages=tuple(messages),
    )
