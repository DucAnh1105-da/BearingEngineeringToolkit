# V0.22 — Laminar Pipe CFD Acceptance Assessment

## Purpose

V0.22 adds a deterministic post-solve screening step for the laminar circular-pipe benchmark. It separates two checks that must not be conflated:

1. **Residual screening:** the largest final continuity/momentum residual must not exceed a configurable tolerance.
2. **Analytical comparison:** the relative difference between Fluent pressure drop and the Hagen–Poiseuille reference must not exceed a configurable percentage.

The defaults (maximum residual 1e-5 and pressure-drop difference 5%) are project screening criteria, not universal CFD standards. Users must justify or adjust them for the solver settings, mesh, discretization schemes, and engineering purpose.

## API

```python
from bearing_toolkit.simulation.laminar_pipe_validation import (
    LaminarPipeAcceptanceCriteria,
    assess_laminar_pipe_result,
)

criteria = LaminarPipeAcceptanceCriteria(
    residual_tolerance=1.0e-5,
    max_pressure_error_percent=5.0,
)
report = assess_laminar_pipe_result(cfd_result, criteria)
print(report.accepted)
print(report.messages)
```

## Interpretation

A passing report means only that the captured final residuals and the pressure-drop comparison satisfy the selected screening limits. It does **not** establish mesh independence, mass conservation, correct boundary conditions, temporal independence, discretization accuracy, or validity of the physical model. The analytical pipe solution assumes fully developed steady laminar flow, whereas boundary-to-boundary CFD pressure can include entrance and exit effects.

The automated tests use a synthetic result object. GitHub CI does not launch Ansys Fluent. A live Fluent run on an installed and licensed Ansys environment remains necessary before claiming solver validation.
