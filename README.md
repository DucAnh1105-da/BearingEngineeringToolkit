# Bearing Engineering Toolkit

A modular Python toolkit for preliminary rolling-bearing calculations, mechanical analysis preparation, vibration processing, thermal estimates, and CFD workflow development.

The project is organized around transparent engineering models with SI units, explicit assumptions, and automated tests. Optional integrations are kept separate so analytical modules can be used without an Ansys installation.

## Current capabilities

| Area | Capability | Current scope |
|---|---|---|
| Core | Bearing and material data models | Validated SI-oriented inputs |
| Contact mechanics | Hertz contact | Sphere-on-flat analytical approximation |
| Bearing calculations | Radial load distribution and basic rating life | Simplified radial loading; basic ISO 281 L10 relation |
| Geometry and meshing | Simplified bearing assembly and Gmsh adapter | Preliminary geometry; raceway details are omitted |
| Mechanical simulation | PyMechanical adapter and Static Structural preprocessing | STEP import, material assignment, mesh generation, analysis creation; no boundary conditions or solve automation yet |
| Dynamics | Ball-bearing characteristic frequencies | FTF, BPFO, BPFI, and BSF under idealized kinematics |
| Vibration | Time-series validation and FFT amplitude spectrum | Basic single-sided spectrum; no envelope analysis or classifier |
| Thermal | Cylindrical-wall thermal resistance | One-dimensional steady conduction and convection |
| CFD | PyFluent session adapter, Fluent CFF mesh reader, Gmsh pipe mesh generator, laminar pipe workflow, and mesh preflight diagnostics | Constant-property oil, laminar model, boundary setup, steady solve, analytical pressure comparison, and named-zone validation; live Fluent run remains unverified |
| Lubrication flow | Passage velocity, hydraulic diameter, Reynolds number, mass flow, and laminar oil-feed pressure loss | Preliminary steady internal-flow calculations and straight circular-tube Hagen–Poiseuille model |

## Installation

Python 3.14 or newer is required.

Install the development dependencies:

    python -m pip install -e ".[dev]"

Optional capabilities can be installed separately:

    python -m pip install -e ".[numerical]"
    python -m pip install -e ".[cad]"
    python -m pip install -e ".[ansys]"
    python -m pip install -e ".[cfd]"
    python -m pip install -e ".[cfd-mesh]"

The Ansys extras require a separately installed and licensed Ansys product. Installing the Python package does not install Ansys Mechanical or Fluent.

## Quick start: preliminary lubrication flow

    from bearing_toolkit.cfd import (
        FlowPassage,
        LubricantProperties,
        calculate_internal_flow,
    )

    oil = LubricantProperties(
        name="Reference oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )

    passage = FlowPassage(
        cross_section_area_m2=7.854e-5,
        wetted_perimeter_m=3.142e-2,
    )

    result = calculate_internal_flow(
        lubricant=oil,
        passage=passage,
        volumetric_flow_rate_m3_s=1.0e-5,
    )

    print(f"Mean velocity: {result.mean_velocity_m_s:.4f} m/s")
    print(f"Hydraulic diameter: {result.hydraulic_diameter_m:.4f} m")
    print(f"Reynolds number: {result.reynolds_number:.1f}")
    print(f"Mass flow rate: {result.mass_flow_rate_kg_s:.6f} kg/s")

The values above are illustrative inputs, not a lubricant specification or bearing design recommendation.

## Run the laminar Fluent pipe case

The solver requires an installed and licensed Ansys Fluent environment and a Fluent-native mesh with zones named `fluid`, `inlet`, `outlet`, and `wall`:

    python examples/cfd/run_laminar_pipe.py path/to/pipe.msh.h5

The example uses an illustrative reference oil and pipe operating point. See `docs/methodology/laminar_pipe_cfd.md` before adapting the inputs.

## Validate a Fluent-native pipe mesh

Run this on a machine with Ansys Fluent installed and licensed:

    python examples/cfd/validate_fluent_pipe_mesh.py path/to/pipe.msh.h5 --output reports/mesh_check.json

This launches Fluent, checks the mesh, and exports the zone inventory. The repository CI uses mocked sessions and does not perform a live Ansys run.

## Development and tests

    python -m pytest
    ruff check src tests

The test suite uses analytical identities, limiting cases, and input-validation checks. External Ansys and Gmsh operations require separate environment-level verification; passing unit tests does not imply that a live solver run has been completed.

## Engineering limitations

The current models are preliminary and intentionally bounded. They do not constitute a complete bearing design, elastohydrodynamic lubrication (EHL) solver, multiphase oil-air model, or validated rotating-bearing CFD workflow. Refer to the theory and methodology notes for each model's assumptions and exclusions.

## Roadmap

- [x] V0.11 — PyFluent session adapter
- [x] V0.12 — Lubricant properties and preliminary internal-flow calculations
- [x] V0.13 — Circular oil-feed passage and laminar pressure-drop verification
- [x] V0.14 — Gmsh mesh preparation for a straight circular oil-feed passage
- [x] V0.15 — PyFluent reader for native CFF mesh files
- [x] V0.16 — Automated laminar circular-pipe Fluent setup and analytical comparison workflow
- [x] V0.17 — Fluent mesh-zone inventory and preflight validation
- [x] V0.18 — Fluent-native mesh preflight runner with JSON diagnostics
- [ ] V0.19 — Live Fluent solver validation and Gmsh-to-Fluent interoperability
- [ ] V0.20 — Thermal and rotating-wall effects after baseline verification

## License

No license file has been added yet. Until one is added, the repository has no explicit open-source license.
