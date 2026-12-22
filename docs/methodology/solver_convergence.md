# PyFluent monitor-based convergence assessment

## Purpose

V0.26 connects the pure-Python convergence checks to monitor histories already available in a Fluent solver session. It reads four monitor sets:

- `residual`: residual histories for continuity and momentum equations.
- `pressure-drop`: a report monitor representing inlet pressure minus outlet pressure.
- `mass-flow-inlet`: mass-flow report for the inlet boundary.
- `mass-flow-outlet`: mass-flow report for the outlet boundary.

The pressure and mass-flow report monitors must be created in the Fluent case before assessment. This module reads monitor data; it does not silently create or alter Fluent report definitions.

## Example

```python
from bearing_toolkit.simulation import (
    FluentSession,
    FluentSessionConfig,
    SolverConvergenceCriteria,
    assess_fluent_solver_convergence,
)

with FluentSession.launch(FluentSessionConfig(processor_count=2)) as session:
    session.client.settings.file.read_case_data(file_name="prepared_pipe.cas.h5")
    session.client.settings.solution.run_calculation.iterate(iter_count=500)
    assessment = assess_fluent_solver_convergence(
        session,
        pressure_drop_monitor_set="pressure-drop",
        inlet_mass_flow_monitor_set="mass-flow-inlet",
        outlet_mass_flow_monitor_set="mass-flow-outlet",
        criteria=SolverConvergenceCriteria(
            residual_tolerance=1e-5,
            pressure_stability_percent=0.5,
            mass_imbalance_percent=1.0,
            pressure_window=10,
        ),
    )
    print(assessment.report.accepted)
    print(assessment.report.messages)
```

If a monitor set contains multiple report series, pass the corresponding `*_series` argument explicitly. Otherwise, the module requires an unambiguous single series. PyFluent may return NumPy arrays; these are converted to immutable tuples before validation.

## Interpretation

A passing result means only that the configured final residuals, pressure-drop plateau, and inlet/outlet mass-flow balance satisfy the selected numerical screening thresholds. It does not establish mesh independence, physical-model validity, correct boundary conditions, or agreement with experimental measurements.

The pressure-drop monitor must be defined consistently as inlet minus outlet pressure. Mass flow is compared by magnitude because Fluent commonly uses opposite outward-normal signs at inlet and outlet surfaces.

## Current boundary

This release does not generate report definitions automatically and does not launch a live Fluent solver in CI. The next milestone will automate monitor/report-definition creation and verify the workflow against an installed Fluent release.
