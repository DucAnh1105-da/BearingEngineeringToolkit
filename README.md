# Bearing Engineering Toolkit

**A Python-Based Platform for Rolling Bearing Analysis and Simulation**

Bearing Engineering Toolkit is a modular engineering software project for investigating rolling-element bearings and bearing systems. It connects analytical calculations, geometry and meshing workflows, finite element analysis (FEA), vibration analysis, thermal investigation, and computational fluid dynamics (CFD).

> **Development status:** V0.7 — foundational bearing data models, Hertzian sphere-on-flat contact, simplified radial load distribution, and basic rating-life calculations. This project is a research and learning toolkit, not a certified bearing-design tool.

## Current capabilities

- SI-based immutable bearing geometry and isotropic material data models.
- Input validation for physical ranges, finite values, and invalid boolean inputs.
- Classical Hertzian sphere-on-flat contact: equivalent modulus, contact radius, area, maximum pressure, and elastic approach.
- Simplified zero-clearance radial load distribution across equally spaced rolling elements.
- Basic L10 rating-life calculations for ball and roller bearings.
- Simplified concentric ring-and-ball assembly layout.
- Optional Gmsh OpenCASCADE tetrahedral mesh generation for the simplified geometry.
- Optional PyMechanical remote-session adapter with script execution and lifecycle management.
- Static Structural preprocessing from STEP: geometry import, material assignment, global meshing, and analysis creation.
- Automated tests for validation, equilibrium, symmetry, and reference calculations.

## Planned capabilities

| Module | Planned scope | Status |
|---|---|---|
| Core data models | Bearing geometry and material properties | Implemented |
| Hertz contact | Idealized sphere-on-flat contact | Implemented |
| Load distribution | Simplified zero-clearance radial load sharing | Implemented |
| Bearing life | Basic L10 rating life | Implemented |
| CAD and meshing | Simplified assembly layout and Gmsh mesh generation | Implemented (prototype) |
| FEA integration | PyMechanical session and Static Structural preprocessing | Preprocessing prototype implemented; boundary conditions and solving planned |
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
python -m pip install -e ".[dev,cad,ansys]"
python -m pytest
python -m bearing_toolkit
```

If PowerShell script execution is restricted, activate the environment through your IDE or invoke its interpreter directly.

## Engineering methodology

Every implemented model should document governing equations, assumptions, input quantities, units, valid ranges, numerical method, verification cases, validation evidence, and limitations.

Verification and validation are treated separately. Agreement with a numerical solver alone does not establish physical validity.

## Model limitations

The Hertz implementation is the classical frictionless elastic sphere-on-flat solution, not an elliptical ball-to-raceway solver. The radial load distribution assumes zero internal clearance, pure radial loading, equally spaced elements, zero nominal contact angle, and rigid rings. The basic L10 calculation does not apply modified-life factors. The initial CAD geometry is a simplified meshing prototype without raceway grooves, cage, seals, fillets, or validated contact surfaces. These models are preliminary analytical tools and require validation before engineering design use.

## Development roadmap

- [x] V0.1 — Repository scaffold and development tooling
- [x] V0.2 — Bearing geometry and material data models with validation
- [x] V0.3 — Hertz sphere-on-flat contact model and verification tests
- [x] V0.4 — Simplified radial load distribution and basic L10 life
- [x] V0.5 — Simplified bearing assembly geometry and optional Gmsh meshing workflow
- [x] V0.6 — PyMechanical remote-session adapter scaffold
- [x] V0.7 — STEP import, material assignment, mesh generation, and Static Structural setup
- [ ] V0.8 — Bearing-specific contacts, boundary conditions, solving, and result import
- [ ] V0.9 — Dynamics and vibration analysis
- [ ] V0.10 — Thermal and CFD extensions
- [ ] V1.0 — Integrated desktop application and reporting

## Engineering data policy

Do not invent catalog dimensions, dynamic load ratings, or material properties. Store manufacturer data only with a traceable source, edition, page, and redistribution permission. Use explicit units in variable names and convert to SI at module boundaries.

## Contributing

Contributions should include tests, clear units, documented assumptions, and references for engineering methods. Keep large solver outputs and proprietary datasets out of the repository.

## License

No license has been selected yet. Until a license is added, all rights are reserved by the copyright holder.
