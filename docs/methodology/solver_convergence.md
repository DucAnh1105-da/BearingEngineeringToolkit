# PyFluent monitor-based convergence assessment

## Purpose

V0.26 connects the pure-Python convergence checks to monitor histories already available in a Fluent solver session. It reads four monitor sets:

- `residual`: residual histories for continuity and momentum equations.
- Either `pressure-drop`: a report monitor representing inlet pressure minus outlet pressure; or both `pressure-inlet-rplot` and `pressure-outlet-rplot`, from which the toolkit derives pressure drop as inlet minus outlet.
- `mass-flow-inlet`: mass-flow report for the inlet boundary.
- `mass-flow-outlet`: mass-flow report for the outlet boundary.

The automated pipe workflow creates inlet/outlet static-pressure and mass-flow surface report definitions, with report files and plots, before initialization. Their report-plot names are `pressure-inlet-rplot`, `pressure-outlet-rplot`, `mass-flow-inlet-rplot`, and `mass-flow-outlet-rplot`. The convergence extractor supports both a precomputed pressure-drop history and the pair of inlet/outlet surface-pressure histories. For the latter, it verifies identical iteration axes before calculating the pressure difference in Python; no Fluent expression-report API is assumed.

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
        pressure_inlet_monitor_set="pressure-inlet-rplot",
        pressure_outlet_monitor_set="pressure-outlet-rplot",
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

When using the two surface-pressure monitors, their iteration axes must match exactly; pressure drop is calculated as inlet minus outlet for each matched iteration. The residual and both mass-flow monitor axes must also match the pressure axis exactly. When using a single pressure-drop monitor, that report must already represent inlet minus outlet pressure. Mass flow is compared by magnitude because Fluent commonly uses opposite outward-normal signs at inlet and outlet surfaces.

## Current boundary

The workflow creates four surface report definitions automatically. The pressure difference is derived in Python from the two surface-pressure histories, avoiding an unverified Fluent expression-report settings API. GitHub CI validates the settings-tree configuration and monitor processing with mocks; it does not launch a live Fluent solver. Verify generated report-plot names and history extraction on the installed Fluent release before relying on them for convergence decisions.


## V0.31 data-integrity checks

The convergence extractor now checks all four monitor timelines (residual, pressure, inlet mass flow, and outlet mass flow) before calculating the screening report. Every numeric series must contain exactly one value per iteration entry. This prevents a plausible-looking convergence result from being assembled from truncated or offset monitor histories. It does not interpolate, resample, or infer missing iterations.
