# Release Checklist

- [ ] Confirm `pyproject.toml` and `bearing_toolkit.__version__` match.
- [ ] Run Ruff and the complete test suite on Python 3.14.
- [ ] Build a wheel and install it into a clean environment.
- [ ] Run CLI help, version, preflight, and example workflow commands.
- [ ] Confirm Gmsh and Ansys integrations remain optional at import time.
- [ ] Run Gmsh-enabled CI jobs on the declared minimum (4.13.0) and current supported
  version (5.0.0); the tests must execute rather than skip.
- [ ] Test Gmsh-dependent examples on an environment with the Gmsh native runtime.
- [ ] Reopen generated bearing meshes and verify non-empty physical groups, 3D
  topology, and positive finite element-quality values.
- [ ] Verify that the Boolean overlap fraction, per-element overlap, and fluid
  volume are recorded and the overlap is not presented as physical contact,
  deformation, or lubricant-film thickness.
- [ ] Validate Gmsh mesh import and zone types in a compatible Fluent installation
  before making a solver-compatibility claim.
- [ ] Record operating-system and optional-solver compatibility evidence.
- [ ] Keep live Fluent validation pending until actual case, mesh, monitor, and
  solver-log evidence is reviewed.
- [ ] Select and add a project license before publishing a licensed release.
- [ ] Tag the reviewed release commit and publish notes from `CHANGELOG.md`.

N0 local evidence: Gmsh 4.13.0, 4.13.1 and 5.0.0 native SDK integration runs passed
on Windows 11/Python 3.14.10. These checks do not complete the CI, Fluent-import,
real-solver, or project-license items above.
