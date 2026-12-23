# Release Checklist

- [ ] Confirm `pyproject.toml` and `bearing_toolkit.__version__` match.
- [ ] Run Ruff and the complete test suite on Python 3.14.
- [ ] Build a wheel and install it into a clean environment.
- [ ] Run CLI help, version, preflight, and example workflow commands.
- [ ] Confirm Gmsh and Ansys integrations remain optional at import time.
- [ ] Test Gmsh-dependent examples on an environment with the Gmsh runtime.
- [ ] Record operating-system and optional-solver compatibility evidence.
- [ ] Keep live Fluent validation pending until actual case, mesh, monitor, and
  solver-log evidence is reviewed.
- [ ] Select and add a project license before publishing a licensed release.
- [ ] Tag the reviewed release commit and publish notes from `CHANGELOG.md`.
