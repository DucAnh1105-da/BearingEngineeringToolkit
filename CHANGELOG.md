# Changelog

## Unreleased — N0 Gmsh reliability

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
  has not yet been pushed, so no post-change GitHub Actions result is available.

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
