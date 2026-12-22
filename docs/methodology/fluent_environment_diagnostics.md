# Fluent environment preflight diagnostics

## Purpose

The toolkit provides a non-destructive preflight inspection for an active PyFluent solver session. It checks:

- Fluent product version and gRPC server health.
- Cell zones and face zones exposed by the loaded mesh.
- Non-empty entity counts for required zones.
- Required surface report definitions.
- Required report-plot monitor sets.

The preflight routine does not create report definitions, modify the mesh, change boundary conditions, initialize the solution, or run iterations. It reports failures independently so one missing item does not hide the remaining diagnostics.

## Python API

```python
from bearing_toolkit.simulation import inspect_fluent_environment

report = inspect_fluent_environment(session)
print(report.ready)

for check in report.checks:
    print(check.status, check.name, check.details)

payload = report.to_dict()
```

The default pipe-case requirements are:

- Cell zone: `fluid`.
- Face zones: `inlet`, `outlet`, and `wall`.
- Report definitions: `pressure-inlet`, `pressure-outlet`, `mass-flow-inlet`, and `mass-flow-outlet`.
- Monitor sets: `residual`, `pressure-inlet-rplot`, `pressure-outlet-rplot`, `mass-flow-inlet-rplot`, and `mass-flow-outlet-rplot`.

Pass custom tuples to the function for a different case topology or naming convention. The report's `ready` property is false if any requested check fails.

## Command-line example

On a machine with an installed and licensed Fluent release and the optional CFD dependency:

```powershell
python examples/cfd/diagnose_fluent.py --output reports/fluent_diagnostics.json
```

To load and check a mesh before inspection:

```powershell
python examples/cfd/diagnose_fluent.py pipe.neu --output reports/fluent_diagnostics.json
```

The example uses two solver processes by default. Change this with `--processors` if appropriate for the available hardware.

## Interpretation and limitations

- A successful preflight means the requested software objects are visible and the server reports healthy. It does not prove that the physical model, mesh quality, boundary conditions, discretization, or solution are valid.
- Zone entity counts are not mesh-quality metrics. Use Fluent's mesh check and the toolkit's mesh diagnostics for additional checks.
- Monitor-set presence does not prove that monitor histories contain enough iterations or have converged. Use `assess_fluent_solver_convergence` after a solve.
- The test suite uses fake PyFluent objects. CI does not start Ansys Fluent. Run the command on the target Fluent installation to complete environment-level validation.
