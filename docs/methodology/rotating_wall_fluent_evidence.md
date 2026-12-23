# Rotating-Wall Fluent Evidence Manifest

## Purpose

The evidence manifest records the metadata needed to interpret a future live Fluent
rotating-wall validation: Fluent and PyFluent versions, case and mesh references,
rotor and housing wall zones, angular velocity, rotation axis, torque monitor CSV,
analytical torque reference, iteration count, and the declared validation outcome.

The manifest is deliberately separate from solver automation. It does not launch
Fluent, inspect case files, verify that referenced paths exist, or authenticate
the declared solver version and run status.

## Python API

```python
from bearing_toolkit.cfd import RotatingWallFluentEvidenceManifest
from bearing_toolkit.simulation.export import export_simulation_report

manifest = RotatingWallFluentEvidenceManifest(
    fluent_version="2026 R1",
    pyfluent_version="0.45.1",
    case_file="case/rotating_wall.cas.h5",
    mesh_file="mesh/rotating_wall.msh.h5",
    rotor_wall_zone="rotor-wall",
    housing_wall_zone="housing-wall",
    torque_monitor_csv="reports/rotor-torque.csv",
    angular_velocity_rad_s=120.0,
    rotation_axis_origin_m=(0.0, 0.0, 0.0),
    rotation_axis_direction=(0.0, 0.0, 1.0),
    analytical_torque_nm=0.12,
)

export_simulation_report(manifest, "reports/fluent-evidence.json")
```

A metadata-only manifest defaults to `live_solver_run_completed=False`. To declare
a completed run, set the flag to true and provide a positive iteration count and
a boolean validation outcome. The `live_validation_passed` property is true only
when the run is declared complete and its validation outcome is true.

## Interpretation

This is a traceability record, not proof of a successful simulation. Confirm the
referenced case, mesh, and monitor files manually and retain the original Fluent
outputs alongside the manifest. A live validation milestone must not be marked
complete based solely on a manifest or mocked CI tests.
