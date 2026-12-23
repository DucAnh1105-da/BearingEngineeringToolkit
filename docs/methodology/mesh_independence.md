# V0.23 — Three-Grid Mesh Independence Assessment

## Purpose

This module evaluates mesh sensitivity of a scalar CFD quantity, currently demonstrated with pipe pressure drop. It implements a three-grid Richardson extrapolation and Grid Convergence Index (GCI) estimate.

## Required study design

Run the same physical case on three systematically refined meshes:

- Keep geometry, fluid properties, boundary conditions, solver models, discretization schemes, and convergence requirements unchanged.
- Record the total fluid cell count and the same monitored pressure-drop quantity for each mesh.
- Use coarse, medium, and fine meshes with approximately equal characteristic refinement ratios.
- Ensure all three simulations are converged independently before comparing them.

For a fixed three-dimensional domain, the characteristic mesh size is approximated as (h \propto N^{-1/3}), where (N) is the cell count. The implementation checks that adjacent refinement ratios are sufficiently similar.

## Method

The apparent order is estimated from the ratio of successive solution differences. Richardson extrapolation estimates the zero-grid-spacing value. The fine-grid GCI is reported as a percentage using a configurable safety factor (default 1.25).

The implementation requires monotonic convergence and rejects oscillatory sequences, invalid values, and materially inconsistent refinement ratios. It does not silently produce a GCI for an unsuitable three-grid sequence. If characteristic cell sizes are supplied for all three meshes, those sizes determine refinement ratios; otherwise the three-dimensional cell-count estimate is used. The report flags whether the asymptotic-range indicator is within its configured tolerance of one.

## Mesh quality summaries

`assess_mesh_quality()` provides an Ansys-independent summary for per-cell skewness,
orthogonal quality, and aspect ratio samples. It reports the cell count and the
minimum, arithmetic mean, and maximum for each metric. Optional wall-adjacent-cell
`wall_y_plus` samples summarize near-wall resolution and may contain fewer values than
the volume-cell metrics. Values must be finite and within each metric's documented
range. The function summarizes
data supplied by the caller; it does not extract mesh values from Fluent.

```python
from bearing_toolkit.simulation import assess_mesh_quality

quality = assess_mesh_quality(
    skewness=skewness_by_cell,
    orthogonal_quality=orthogonal_quality_by_cell,
    aspect_ratio=aspect_ratio_by_cell,
    wall_y_plus=wall_y_plus_by_cell,
)
print(quality.cell_count, quality.skewness.maximum, quality.wall_y_plus)
```

## API

```python
from bearing_toolkit.simulation.mesh_independence import (
    MeshStudyPoint,
    assess_mesh_independence,
)

points = (
    MeshStudyPoint("coarse", cell_count=..., pressure_drop_pa=...),
    MeshStudyPoint("medium", cell_count=..., pressure_drop_pa=...),
    MeshStudyPoint("fine", cell_count=..., pressure_drop_pa=...),
)
report = assess_mesh_independence(points)
print(report.apparent_order)
print(report.richardson_extrapolated_pressure_drop_pa)
print(report.fine_grid_gci_percent)
print(report.asymptotic_range_satisfied)
```

## Interpretation and limitations

GCI is a numerical discretization-uncertainty estimate under the assumptions of systematic refinement and asymptotic convergence. Cell count alone cannot guarantee geometrically similar refinement, especially for unstructured meshes with local refinement. For high-consequence work, use representative cell-size measures, document mesh quality, and examine more than one quantity of interest.

A low GCI does not validate the physical model, material properties, boundary conditions, turbulence/laminar assumptions, or solver implementation. All values in automated unit tests are synthetic; GitHub CI does not launch Ansys Fluent. A live three-mesh Fluent study remains an environment-level task.
