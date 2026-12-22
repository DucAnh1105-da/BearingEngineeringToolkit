# Three-grid Fluent mesh study

## Purpose

Run one matched laminar oil-pipe CFD case on coarse, medium, and fine Fluent meshes. The example launches a fresh Fluent session for each mesh, records its fluid cell count, solves the same physical case, and calculates Richardson extrapolation and fine-grid GCI from the three pressure-drop results.

## Inputs

Provide three GAMBIT Neutral `.neu` or Fluent CFF `.msh.h5` meshes. They must represent the same geometry and use the required zone names: `fluid`, `inlet`, `outlet`, and `wall`. Meshes must be systematically refined and approximately geometrically similar.

## Run

```powershell
python examples/cfd/run_three_grid_study.py coarse.neu medium.neu fine.neu --cores 2 --iterations 500 --output reports/mesh_study.json
```

The default oil properties and pipe geometry are identical to the reference single-mesh example. Adjust the script or expose a reviewed configuration file before using different physical cases. The script uses a separate Fluent process for each mesh, sequentially, to limit memory use and avoid carrying solution state between grids.

## Output

The JSON report contains the mesh path, Fluent version, fluid cell count, pressure drop, residual values, per-mesh screening results, apparent order, Richardson-extrapolated pressure drop, and fine/medium GCI estimates. GCI is calculated only when all three meshes pass the configured final-residual screening. Analytical pressure-drop error is reported separately because coarse-grid discretization error is expected and should not invalidate a mesh-convergence study by itself. Set these with `--residual-tolerance` and `--max-pressure-error-percent`.

## Important interpretation

The script currently uses a fixed iteration count per mesh and screens only the final residual values plus analytical pressure-drop error. Inspect residual histories and pressure monitors before treating any result as converged. It does not automatically enforce a residual acceptance threshold, establish mass conservation, or prove mesh quality. The GCI implementation rejects non-monotonic pressure convergence and materially inconsistent refinement ratios. The cell-count approximation (h\propto N^{-1/3}) is only a proxy for characteristic mesh size in a 3D domain.

This example has not been verified against a live Fluent installation in CI. Run it only where a compatible Ansys Fluent installation and PyFluent are available.
