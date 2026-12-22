# Simulation report export

## Supported report types

The `export_simulation_report` function writes these immutable result objects:

- `LaminarPipeCFDResult`
- `LaminarPipeAcceptanceReport`
- `FluentSolverConvergenceAssessment`

The JSON format includes a `schema_version` and `report_type` field. CSV output is a single flattened record; nested values such as residual pairs and messages are JSON-encoded inside their cells.

## Example

```python
from bearing_toolkit.simulation import export_simulation_report

export_simulation_report(pipe_result, "reports/pipe_result.json")
export_simulation_report(pipe_result, "reports/pipe_result.csv")
export_simulation_report(convergence_assessment, "reports/convergence.json")
export_simulation_report(acceptance_report, "reports/acceptance.csv")
```

Parent directories are created automatically. Files are written to a temporary sibling and atomically replaced after a successful serialization, avoiding partially written reports. The destination extension must be `.json` or `.csv`.

## Scope

The exporter does not run Fluent, validate the physics, or infer missing monitors. It serializes results already produced by the calculation and assessment layers. A successful export is a reporting operation, not evidence of CFD convergence or validation.
