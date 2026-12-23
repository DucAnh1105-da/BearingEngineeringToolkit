# Project Roadmap and Milestones

This roadmap separates the project into deliverable-based milestones. A milestone is
complete only when its acceptance criteria are met. Passing mocked CI tests does not
count as live Ansys validation.

## Project direction

Build a modular Python toolkit for bearing engineering, with independently testable
analytical models, CAD/mesh preparation, Ansys automation adapters, simulation
post-processing, and reproducible engineering reports.

The project is developed in layers so that useful functionality remains available
without an Ansys installation. Live Ansys work is gated by access to a compatible,
licensed environment.

## Milestone overview

| Milestone | Focus | Status |
|---|---|---|
| M0 | Repository foundation and engineering conventions | Complete |
| M1 | Core analytical bearing calculations | Complete (initial scope) |
| M2 | CAD geometry and mesh workflow | Complete (initial scope) |
| M3 | Vibration and signal-processing foundations | Complete (initial scope) |
| M4 | Lubrication and thermal analytical models | Complete (initial scope) |
| M5 | CFD workflow infrastructure and verification utilities | Complete (initial scope) |
| M6 | Rotating-wall torque analytical validation pipeline | Complete (initial scope) |
| M7 | Live Fluent validation and evidence integrity | In progress (M7.1–M7.2 software complete; M7.3–M7.4 require live Fluent evidence) |
| M8 | Mesh/time-step independence and numerical verification | In progress (quality summaries implemented; rotating-wall mesh-family evidence remains outstanding) |
| M9 | Bearing-specific CFD physics and geometry | In progress (N0 mesh generation, reopen, topology, physical-group, and positive-quality checks passed locally on Gmsh 4.13.0/4.13.1/5.0.0 and in published CI run 51315509512 on 4.13.0/5.0.0 with 484 passed and zero skipped in each job; Fluent import, bearing mesh-independence, and solver validation remain outstanding) |
| M10 | Coupled bearing thermal, lubrication, and structural workflows | In progress (analytical orchestration and balance checks implemented; structural feedback and live CFD coupling remain outstanding) |
| M11 | Product-quality interface, examples, packaging, and release | In progress (N5.4R locally built and inspected wheel/sdist, installed and exercised the wheel, and matched the rebuilt wheel payload; byte-for-byte archive reproducibility is not established; source and sample-data rights remain unresolved; corrected CI is pending a remote run) |

“Complete (initial scope)” means the currently documented subset exists; it does not
mean the engineering domain is fully solved or experimentally validated.

## M0 — Repository foundation and engineering conventions

**Objective:** establish a maintainable Python package and repeatable development process.

Deliverables:
- Python package layout, dependency groups, versioning, and public API.
- CI for linting and unit tests.
- Documentation conventions, examples, and explicit model limitations.

Acceptance criteria:
- Clean installation in the supported Python environment.
- CI runs lint and tests on every relevant push.
- Public APIs and assumptions are documented.

## M1 — Core analytical bearing calculations

**Objective:** provide transparent, hand-checkable analytical building blocks.

Deliverables:
- Contact mechanics baseline (current sphere-on-flat Hertz model).
- Basic bearing load distribution and ISO 281 basic rating-life calculation.
- Input validation, units in API names/documentation, and reference examples.

Acceptance criteria:
- Analytical results checked against independently calculated reference cases.
- Limiting cases and invalid inputs tested.
- Limitations such as simplified contact geometry and clearance assumptions stated.

Future extension: ball/raceway elliptical contact and more complete bearing load
distribution; do not imply the current baseline already includes these.

## M2 — CAD geometry and mesh workflow

**Objective:** prepare geometry and meshes for downstream simulation.

Deliverables:
- Simplified bearing geometry generation.
- Gmsh mesh generation and mesh inspection/export utilities.
- Named physical groups and mesh-quality diagnostics.

Acceptance criteria:
- Deterministic geometry/mesh examples.
- Element, physical-group, and quality checks.
- Export formats and solver compatibility stated explicitly.

## M3 — Vibration and signal-processing foundations

**Objective:** support basic bearing vibration signal inspection.

Deliverables:
- Time-series input validation and basic FFT/spectrum analysis.
- Bearing characteristic-frequency calculations.
- Reproducible examples using synthetic or clearly identified sample signals.

Acceptance criteria:
- Frequency-axis and amplitude conventions documented.
- Tests for known sinusoidal signals, sampling constraints, and invalid data.
- No claim of validated fault diagnosis from basic FFT alone.

## M4 — Lubrication and thermal analytical models

**Objective:** establish transparent first-order oil-flow and thermal calculations.

Deliverables:
- Lubricant viscosity-temperature model.
- Laminar pipe-flow pressure-loss benchmark.
- Steady thermo-hydraulic coupling and lumped transient oil-temperature model.
- Rotating-wall narrow-gap Couette estimates.

Acceptance criteria:
- Equations, units, assumptions, and valid operating ranges documented.
- Analytical limiting cases and parameter trends tested.
- Clearly distinguish first-order estimates from full EHL, conjugate heat transfer,
  multiphase, and bearing-scale CFD.

## M5 — CFD workflow infrastructure and verification utilities

**Objective:** make CFD setup, monitoring, and result assessment more reproducible.

Deliverables:
- PyFluent session adapter and environment preflight.
- Mesh-zone inspection and Fluent mesh import checks.
- Solver residual, pressure, mass-flow, and monitor extraction.
- Convergence, acceptance, three-grid GCI, and JSON/CSV reporting.

Acceptance criteria:
- Mocked adapter tests cover API interaction and failure handling.
- Ansys-independent calculations have analytical tests.
- Reports reject missing, non-finite, misaligned, or malformed monitor data.
- Documentation explicitly distinguishes mock CI from real Fluent execution.

## M6 — Rotating-wall torque analytical validation pipeline

**Objective:** assemble an auditable analytical baseline and torque-monitor workflow.

Deliverables:
- Rotating/stationary wall configuration and read-back checks.
- Couette torque/power baseline and sensitivity study.
- Torque-history CSV ingestion and stability assessment.
- Analytical torque comparison and versioned JSON/CSV export.
- Structured Fluent evidence manifest.

Acceptance criteria:
- Unit and integration tests cover stable, unstable, mismatched, and malformed data.
- Sign convention, axis, units, and torque origin are documented.
- The analytical estimate is described as a screening baseline, not a complete
  bearing torque-loss model.

## M7 — Live Fluent validation and evidence integrity

**Objective:** verify that the automation and analytical workflow works in an actual
installed Ansys Fluent environment and preserve evidence of that run.

### M7.1 — Evidence-file integrity
- Resolve and validate case, mesh, and monitor file paths.
- Calculate SHA-256 checksums and record file sizes.
- Record Fluent/PyFluent versions, run timestamp, zone names, rotation axis,
  angular velocity, units, iteration count, and output references.
- Detect missing or changed evidence files.

Acceptance criteria: deterministic checksum tests; missing-file and modified-file
tests; a manifest that can be independently re-checked.

### M7.2 — Installed-environment preflight
- Detect Python, PyFluent, Fluent executable/session availability, and license errors.
- Record versions and environment diagnostics without starting an expensive solve.

Acceptance criteria: actionable diagnostics and mocked tests; no false claim that
preflight alone proves solver correctness.

### M7.3 — Live rotating-wall smoke test
- Use a small, documented concentric-cylinder Couette case.
- Confirm zone names, rotation axis, wall motion, units, and boundary read-back.
- Run a bounded solve and export torque monitor history.

Acceptance criteria: retained case/mesh/monitor files, checksums, solver logs,
version metadata, and successful boundary-condition read-back from the actual
installed Fluent release.

### M7.4 — Analytical comparison
- Compare the live torque monitor with the Couette analytical estimate.
- Report relative error, sign agreement, final-window stability, and configured
  acceptance tolerances.

Acceptance criteria: a reproducible report with all inputs and evidence references.
The milestone remains incomplete until a real Fluent run is recorded.

## M8 — Mesh and numerical independence

**Objective:** quantify numerical uncertainty rather than relying on a single mesh.

Deliverables:
- At least three systematically refined meshes for the rotating-wall benchmark.
- Ansys-independent mesh-quality and optional near-wall resolution summaries are implemented; live Fluent extraction and three-grid rotating-wall evidence remain outstanding.
- Grid convergence index (GCI) or a justified alternative.
- Iteration/time-step sensitivity where transient calculations are introduced.

Acceptance criteria:
- Refinement ratios and monitored quantities documented.
- Convergence and asymptotic-range assumptions checked.
- Numerical uncertainty reported separately from analytical-model discrepancy.

## M9 — Bearing-specific CFD physics and geometry

**Objective:** move beyond the straight pipe and ideal concentric-cylinder baseline.

Candidate staged scope:
1. Parameterized bearing/oil-domain geometry and robust named zones.
2. Stationary and rotating bearing components with verified clearances.
3. Oil supply, outlet, and leakage paths.
4. Single-phase laminar baseline before more complex models.
5. Thermal properties and boundary conditions.
6. Only then assess turbulence, cavitation, air entrainment, or multiphase models
   where the physical regime and available validation data justify them.

Acceptance criteria:
- Geometry and boundary conditions traceable to a defined bearing configuration.
- Conservation checks and mesh-independence evidence.
- Model complexity justified by Reynolds/cavitation/thermal regime, not added by default.

## M10 — Coupled bearing engineering workflows

**Objective:** connect validated submodels while preserving traceability.

Candidate deliverables:
- Temperature-dependent lubricant properties coupled to flow.
- Thermal loads and heat-transfer paths.
- Structural deformation/clearance feedback where supported by solver capabilities.
- Bearing vibration/rotordynamic post-processing.
- Parameter studies and uncertainty/sensitivity reports.

Acceptance criteria:
- Coupling variables, units, iteration strategy, and convergence criteria documented.
- Each subsystem validated independently before coupling.
- Energy, mass, and force balance checks where applicable.

## M11 — Product-quality interface and release

**Objective:** turn stable engineering capabilities into a usable toolkit.

Deliverables:
- Consistent command-line interface and configuration files.
- Optional GUI only after core APIs and workflows are stable.
- Example projects, user guide, troubleshooting, and compatibility matrix.
- Packaging, versioned releases, license selection, and changelog.

Acceptance criteria:
- Clean install and documented quick-start on supported environments.
- Examples run or clearly identify required external software/data.
- CI and release checks pass; no unsupported compatibility claims.

Current M11 packaging evidence: local sdist and wheel builds pass with the configured setuptools backend, including an explicit offline build from the existing uv cache. The wheel was inspected, installed into a clean disposable environment, and its module/console CLI and synthetic packaged workflow were exercised. Direct and sdist-rebuilt wheel payloads match. The CI wheel smoke test has not run remotely; remote CI remains pending. See the historical [N5.4 audit](reports/n5.4-wheel-build-installation-audit.md) and superseding [N5.4R recovery report](reports/n5.4r-build-environment-recovery.md).

## Execution rules

1. Work on one milestone or one clearly bounded sub-milestone at a time.
2. Break each milestone into small commits with focused tests and documentation.
3. Run Ruff and the full available test suite after integration changes.
4. Fix CI failures before starting dependent work.
5. Label tests as unit, mocked integration, external-tool integration, or live solver.
6. Never mark an Ansys-dependent milestone complete based only on mocked tests.
7. Keep the project usable on machines without Ansys wherever practical.
8. Avoid heavy local solver runs on constrained hardware; use small cases and
   remote/CI checks for Ansys-independent code.
