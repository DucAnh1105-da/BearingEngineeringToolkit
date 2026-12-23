# Command-Line Interface

The `bearing-toolkit` command uses the Python standard library. The equivalent
module entry point is `python -m bearing_toolkit`.

## Commands

```text
bearing-toolkit --version
bearing-toolkit preflight [--output REPORT.json]
bearing-toolkit workflow CONFIG.json [--output REPORT.json]
```

`preflight` checks Python/PyFluent metadata, executable discovery, and common
license-variable presence without launching Fluent or checking out a license.
`workflow` runs the analytical workflow and mesh-preparation plan described in
`docs/methodology/integrated_bearing_workflow.md`. A non-zero solver status is never
inferred from the workflow because it does not launch Fluent.

## Workflow configuration

The versioned example [`bearing_workflow.json`](../examples/workflows/bearing_workflow.json)
contains these sections:

- `bearing`: dimensions, rolling-element count, type, and contact angle (SI units).
- `lubricant`: base properties plus two ASTM D341 kinematic-viscosity samples.
- `operating`: radial load, speed, dynamic load rating, temperature, and flow rate.
- `flow_passage`: area and wetted perimeter in SI units.
- `mesh`: output path and global size for the preparation plan.
- `thermal_boundary`: optional radial wall thermal boundary inputs.
- `rotating_wall`: optional separate concentric-cylinder Couette case.

The example uses synthetic geometry and illustrative oil data. It is not a catalog
specification or a validated bearing design.

## Output and exit status

When `--output` is supplied, the command writes the versioned JSON report atomically.
Without it, the workflow prints a compact result summary. Exit status 0 means the
workflow's implemented arithmetic checks passed; status 1 means one of those checks
failed; status 2 means the input file or configuration could not be processed. These
checks do not replace engineering review or live solver validation.
