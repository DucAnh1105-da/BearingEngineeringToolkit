# Bearing Engineering Toolkit

**A Python-Based Platform for Rolling Bearing Analysis and Simulation**

Bearing Engineering Toolkit is a modular engineering software project for investigating rolling-element bearings and bearing systems. It connects analytical calculations, geometry and meshing workflows, finite element analysis (FEA), vibration analysis, thermal investigation, and computational fluid dynamics (CFD).

> **Development status:** V0.3 — foundational bearing data models and an idealized Hertz sphere-on-flat contact model. This project is a research and learning toolkit, not a certified bearing-design tool.

## Current capabilities

- SI-based, immutable bearing geometry data model with input validation.
- Isotropic material-property data model with physical-range validation.
- Classical Hertzian sphere-on-flat contact calculation.
- Equivalent elastic modulus, contact radius, contact area, maximum pressure, and elastic approach.
- Unit tests for valid inputs, invalid inputs, symmetry, and a numerical reference case.

## Planned capabilities

| Module | Planned scope | Status |
|---|---|---|
| Core data models | Bearing geometry, materials, configuration | Implemented |
| Analytical calculations | Hertz sphere-on-flat model | Implemented |
| Bearing load distribution | Rolling-element load sharing | Planned |
| Bearing life | Basic rating life with documented ISO 281 assumptions | Planned |
| CAD and meshing | Parametric geometry, Gmsh workflows | Planned |
| FEA integration | Ansys Mechanical / PyMechanical adapters | Planned |
| Dynamics and vibration | Characteristic frequencies, time signals, FFT | Planned |
| Thermal analysis | Heat generation and thermal response | Planned |
| CFD | Lubricant-flow investigations with Ansys Fluent | Planned |
| GUI and reporting | PySide6 interface and engineering reports | Planned |

## Technology stack

- Python 3.14+
- NumPy, SciPy, SymPy, and Pandas (introduced as needed)
- Gmsh for meshing workflows
- Ansys Mechanical, PyMechanical, and Ansys Fluent for optional simulation workflows
- PySide6 for the desktop interface
- Matplotlib / PyVista for visualization
- Pytest and Ruff for development quality

External engineering applications are optional integrations. The analytical core is intended to remain usable without Ansys installed.

## Getting started

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest
python -m bearing_toolkit
```

If PowerShell script execution is restricted, activate the environment through your IDE or invoke its interpreter directly.

## Engineering methodology

Every implemented model should document governing equations, assumptions, input quantities, units, valid ranges, numerical method, verification cases, validation evidence, and limitations.

Verification and validation are treated separately. Agreement with a numerical solver alone does not establish physical validity.

## Model limitations

The current Hertz implementation is the classical frictionless elastic sphere-on-flat solution. It is an equation-verification model, not an elliptical ball-to-raceway contact solver. Bearing groove curvature must be included before using contact results to assess a real bearing.

## Development roadmap

- [x] V0.1 — Repository scaffold, package configuration, tests, and documentation
- [x] V0.2 — Bearing geometry and material data models with validation
- [x] V0.3 — Hertz sphere-on-flat contact model and verification tests
- [ ] V0.4 — Rolling-element load distribution and bearing-life calculations
- [ ] V0.5 — CAD and mesh-generation workflow
- [ ] V0.6 — FEA workflow and result import
- [ ] V0.7 — Dynamics and vibration analysis
- [ ] V0.8 — Thermal and CFD extensions
- [ ] V1.0 — Integrated desktop application and reporting

## Engineering data policy

Do not invent catalog dimensions or material properties. Store manufacturer catalog values only with a traceable source, edition, page, and redistribution permission. Use explicit units in variable names and documentation; convert to SI at module boundaries.

## Contributing

Contributions should include tests, clear units, documented assumptions, and references for engineering methods. Keep large solver outputs and proprietary datasets out of the repository.

## License

No license has been selected yet. Until a license is added, all rights are reserved by the copyright holder.
