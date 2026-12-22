# Solver convergence and conservation screening

## Scope

V0.25 adds a pure-Python assessment function for three independent numerical checks:

1. The final continuity and momentum residuals are below a project-defined threshold.
2. The pressure-drop monitor has reached a plateau over the final configured window.
3. The inlet and outlet mass-flow magnitudes agree within a configured percentage.

The checks are intentionally independent. A small residual alone does not prove that the engineering quantity of interest has stabilized, and a stable pressure monitor does not prove mass conservation.

## API

```python
from bearing_toolkit.simulation import (
    SolverConvergenceCriteria,
    assess_solver_convergence,
)

report = assess_solver_convergence(
    residual_history={
        "continuity": [1e-2, 1e-4, 1e-7],
        "x-velocity": [1e-2, 1e-4, 2e-7],
    },
    pressure_drop_history_pa=[100.0, 100.1, 99.9, 100.0],
    inlet_mass_flow_kg_s=0.0100,
    outlet_mass_flow_kg_s=-0.01002,
    criteria=SolverConvergenceCriteria(pressure_window=4),
)
print(report.accepted, report.messages)
```

## Equations

For the final pressure-monitor window, the reported variation is

`(max(Δp) - min(Δp)) / abs(mean(Δp)) × 100%`.

The mass imbalance is calculated from flow magnitudes:

`abs(abs(m_in) - abs(m_out)) / max(abs(m_in), abs(m_out)) × 100%`.

Using magnitudes allows for Fluent's outward-normal sign convention at inlet and outlet boundaries.

## Limitations and next integration step

The function consumes monitor histories and mass-flow values supplied by the caller. The current live Fluent runner has not yet been extended to extract pressure histories and mass-flow integrals automatically. No live solver result is claimed. Thresholds are project screening values, not universal CFD acceptance standards. A complete validation still requires mesh-quality checks, appropriate boundary conditions, discretization studies, and comparison with suitable experimental or analytical references.
