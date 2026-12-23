# Integrated Bearing Engineering Workflow

`run_bearing_engineering_workflow()` transfers one validated set of SI inputs to
existing bearing, lubrication, thermal, vibration, and CFD-preparation modules.
The report contains the radial load distribution and reconstructed force, basic
L10 rating life, lubricant properties at the operating temperature, passage-flow
estimate, ball-bearing characteristic frequencies when applicable, and a bearing
mesh-preparation plan. Optional inputs add a one-dimensional inner-ring thermal
estimate and a separate concentric-cylinder Couette estimate.

```python
report = run_bearing_engineering_workflow(inputs)
export_simulation_report(report, "reports/bearing-workflow.json")
```

The report's `accepted` property covers only the implemented radial-force and
passage mass-flow arithmetic checks. It does not certify bearing design adequacy,
physical validity, solver convergence, or CFD results. Basic rating life treats
the applied radial load as the equivalent dynamic load. The radial distribution
requires zero contact angle and uses the existing rigid-ring, zero-clearance model.

The workflow never launches Fluent. `live_cfd_run_completed` is always false, and
the mesh plan is metadata only until a mesh generator and real solver workflow are
connected. Thermal and torque outputs remain distinct reduced-order estimates with
their source assumptions documented by the underlying modules.
