# Examples

Each example should state required dependencies, input data, expected outputs, and engineering assumptions. Keep examples reproducible and small.

## CFD mesh-independence study

- `cfd/run_three_grid_study.py` — solve the same reference laminar pipe case on three systematically refined Fluent meshes and export a JSON report containing cell counts, pressure drops, residual data, Richardson extrapolation, and GCI. Requires a local Ansys Fluent installation and PyFluent. See `../docs/methodology/three_grid_fluent_study.md` before running.
