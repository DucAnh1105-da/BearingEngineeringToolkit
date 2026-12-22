# V0.16 — Laminar Circular-Pipe CFD Baseline

## Objective

Run a low-cost, single-phase, steady laminar oil-flow case in Ansys Fluent and compare the boundary-to-boundary absolute-pressure difference with the fully developed Hagen–Poiseuille reference.

## Required mesh

The solver workflow accepts a Fluent-native CFF mesh file (.msh.h5) or a GAMBIT Neutral volume mesh (.neu) exported by the toolkit's Gmsh mesher. The mesh must contain these named zones:

| Zone | Type assigned by workflow | Purpose |
|---|---|---|
| fluid | Fluid cell zone | Oil domain |
| inlet | Velocity inlet | Uniform inlet velocity calculated from flow rate and pipe area |
| outlet | Pressure outlet | Gauge pressure, 0 Pa by default |
| wall | Stationary wall | No-slip pipe wall |

The Gmsh generator can create a GAMBIT Neutral .neu file with the same physical group names, which Fluent can import. A Gmsh-format .msh file itself is not a Fluent mesh and must not be renamed to .msh.h5. A Fluent-native CFF .msh.h5 file from Ansys Meshing or Fluent Meshing is also accepted.

## Reference operating point

The example uses illustrative constant oil properties:

| Property | Value |
|---|---:|
| Density | 860 kg/m³ |
| Dynamic viscosity | 0.046 Pa·s |
| Specific heat | 1900 J/(kg·K) |
| Thermal conductivity | 0.13 W/(m·K) |

Pipe geometry and flow:

- Diameter: 0.010 m
- Length: 0.500 m
- Volumetric flow rate: 1.0 × 10⁻⁶ m³/s
- Mean inlet velocity: approximately 0.01273 m/s
- Reynolds number: approximately 2.38
- Analytical pressure drop: approximately 93.7 Pa

These are a reproducible software verification point, not a real lubricant datasheet or bearing specification.

## Workflow

1. Validate the case configuration and confirm the flow is below the configured laminar Reynolds-number limit.
2. Read the Fluent-native mesh and run Fluent's mesh check.
3. Assign the constant-property oil material to the fluid cell zone.
4. Select the laminar viscous model.
5. Set velocity inlet, zero-gauge-pressure outlet, and stationary wall zone types.
6. Initialize with hybrid initialization and iterate the steady solver.
7. Extract area-averaged absolute pressure at inlet and outlet.
8. Extract final continuity and momentum residual values from Fluent's residual monitor.
9. Reject missing/invalid residual data and non-finite or non-positive pressure drops.
10. Compare the CFD pressure difference with the analytical result and optionally write a JSON report.

## Interpretation and limitations

The comparison uses area-averaged pressure at the inlet and outlet boundaries. The analytical reference assumes fully developed flow; the CFD result can also contain entrance and exit effects. The relative difference is therefore a diagnostic, not an automatic pass/fail criterion.

This baseline is single-phase, incompressible, Newtonian, steady, isothermal, and laminar. It does not model bearing raceways, rotation, oil-air interfaces, cavitation, thermal viscosity variation, or elastohydrodynamic lubrication.

The Python unit tests use a mocked Fluent client. They validate API orchestration, residual-monitor extraction, physical sanity checks, and engineering input calculations, but they do not launch Ansys Fluent or prove that a particular mesh imports and converges. The example script can write a JSON result report containing final residual values. It uses a fixed iteration count; residual values are reported but no convergence threshold is imposed by the toolkit. A live solver run remains an environment-level validation.
