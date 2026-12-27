# Changelog

## Unreleased — Vibration analysis workspace

- Added a FastAPI endpoint for bounded vibration time-history analysis.
- Added CSV import for one-column signals and two-column time/signal records.
- Added time-domain indicators: RMS, peak, peak-to-peak, crest factor, and Pearson kurtosis.
- Added Hann-windowed, coherent-gain-corrected single-sided FFT and dominant spectral peaks.
- Added optional FTF, BPFO, BPFI, and BSF reference overlays using calculated bearing kinematics.
- Documented signal-processing equations, assumptions, input limits, and engineering limitations in
  [the vibration signal analysis methodology](docs/methodology/vibration_signal_analysis.md).

The analysis is intended for engineering screening. It does not perform envelope
demodulation, order tracking, automated fault classification, or live Ansys solver runs.

## Unreleased — N5 offline packaging

- Added the synthetic workflow JSON to wheel package data and a regression test that
  checks the packaged resource stays byte-identical to the repository example.
- Added an isolated clean-install CI smoke check for installed metadata, both CLI
  entry points, and execution of the example workflow from the installed package.
  The check is pending a remote run for these local changes.
- Added the canonical Apache-2.0 license for marked package source modules only;
  56 of 57 package Python modules are marked. One module is withheld for provenance
  review, and documentation and example data remain excluded pending separate review.
- Configured PEP 639 license-file inclusion without a distribution-wide SPDX
  expression; the built-wheel check is pending remote CI.

## N0 — Gmsh reliability (published in 0.49.0)

- Replaced padded OCC bounding-box classification with explicit parametric surface
  evaluation and a documented geometry tolerance. Ambiguous and unsupported faces
  now fail with specific diagnostics.
- Added a configurable rolling-element Boolean overlap (1% by default) to avoid
  zero-gap tangent surfaces that caused 3D meshing to fail. This regularization is not a
  physical contact or lubricant-film model.
- Added atomic mesh output, OCC-map/output checks, duplicate and empty-zone checks,
  and validation of positive finite 3D element quality.
- Expanded real-Gmsh tests for saved/reopened mesh topology, physical-group
  membership, element dimensions, quality, session ownership, Boolean failures and
  output failures. Local native-SDK runs passed on Gmsh 4.13.0, 4.13.1 and 5.0.0.
- Configured CI to run the Gmsh-enabled suite against 4.13.0 and 5.0.0. This change
  passed locally and in published GitHub Actions run
  [51315509512](https://github.com/DucAnh1105-da/BearingEngineeringToolkit/actions/runs/51315509512): Gmsh 4.13.0 and 5.0.0 each reported 484 passed, 0 failed, and 0 skipped.

## 0.49.0

- Added reusable mesh-quality summaries, measured characteristic-size refinement
  checks, asymptotic-range reporting, and JSON/CSV export for mesh and GCI reports.
- Added bearing-specific ring, rolling-element, cage, lubricant-envelope, and named
  boundary-zone descriptors with clearance validation and a mesh-sizing plan.
- Added an integrated analytical bearing workflow with force and mass-flow checks,
  optional thermal and Couette estimates, and explicit live-CFD status.
- Added a JSON-configured command-line interface for workflow reports and Fluent
  environment preflight.
- Corrected evidence-verification report serialization and CI lint failures.

## Release notes

The package provides a preliminary Gmsh bearing oil-envelope mesh generator; the
local generation/topology checks are not Fluent-import validation or live solver
validation. The release does not provide full bearing torque-loss physics or a
project license. See the roadmap and model methodology documents before using
estimates for engineering decisions.
