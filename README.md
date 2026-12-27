# Bearing Engineering Toolkit

A modular Python toolkit for preliminary rolling-bearing calculations, mechanical analysis preparation, vibration processing, thermal estimates, and CFD workflow development.

The project is organized around transparent engineering models with SI units, explicit assumptions, and automated tests. Optional integrations are kept separate so analytical modules can be used without an Ansys installation.

## Current capabilities

| Area | Capability | Current scope |
|---|---|---|
| Core | Bearing and material data models | Validated SI-oriented inputs |
| Contact mechanics | Hertz contact | Sphere-on-flat analytical approximation |
| Bearing calculations | Radial load distribution and basic rating life | Simplified radial loading; basic ISO 281 L10 relation |
| Geometry and meshing | Browser mesh upload and bounded 3D wireframe preview (MSH/VTU/VTK/UNV/INP), triangle/tetra quality descriptors, physical-group and bounds inspection, mesh refinement sizing plan, plus simplified bearing assembly, bearing-specific CFD ring/rolling-element/cage descriptors, lubricant envelope, named boundary-zone registry, and Gmsh OCC oil-envelope mesh generator | Real mesh generation and reopen/topology/quality checks passed locally on Gmsh 4.13.0, 4.13.1, and 5.0.0. Published N0 GitHub Actions run [51315509512](https://github.com/DucAnh1105-da/BearingEngineeringToolkit/actions/runs/51315509512) passed on Gmsh 4.13.0 and 5.0.0 (484 passed, 0 failed, 0 skipped per job). The generator uses a documented 1% rolling-element Boolean overlap regularization; it is not a physical contact or oil-film model. No cage solids, raceway details, feed/leakage paths, transient motion, Fluent-import validation, or real solver validation. See [bearing CFD geometry](docs/methodology/bearing_cfd_geometry.md). |
| Mechanical simulation | PyMechanical adapter and Static Structural preprocessing | STEP import, material assignment, mesh generation, analysis creation; no boundary conditions or solve automation yet |
| Dynamics | Ball-bearing characteristic frequencies | FTF, BPFO, BPFI, and BSF under idealized kinematics |
| Vibration | CSV time-history import, sampling validation, RMS/peak/peak-to-peak/crest-factor/Pearson-kurtosis indicators, Hann-windowed single-sided FFT, envelope spectrum, Welch PSD, spectral features, frequency-band RMS, constant-speed order spectrum, dominant spectral peaks, and optional FTF/BPFO/BPFI/BSF overlays | Screening analysis only; no variable-speed order tracking, automated classifier, or trend alarms. See [vibration signal analysis](docs/methodology/vibration_signal_analysis.md). |
| Thermal | Cylindrical-wall thermal resistance | One-dimensional steady conduction and convection |
| CFD | Browser CFD workspace with laminar pipe and rotating-gap estimates, boundary metadata preflight, exported field CSV post-processing, plus the existing PyFluent session adapter, Fluent CFF mesh reader, Gmsh .msh/GAMBIT-neutral pipe mesh generator, laminar pipe workflow, mesh preflight diagnostics, post-solve acceptance assessment, three-grid mesh-independence/GCI analysis, matched three-mesh Fluent study runner, independent residual/pressure/mass-balance convergence assessment with PyFluent monitor extraction, pressure-drop derivation from matched inlet/outlet pressure histories, strict iteration-axis alignment across residual/pressure/mass-flow monitors, live Fluent environment preflight diagnostics, atomic JSON/CSV report export, Ansys-independent analytical laminar pipe parametric benchmarks, ASTM D341 temperature-dependent lubricant viscosity, steady and transient thermal models, rotating-wall Couette preparation with viscous torque/power estimates and temperature/gap/speed sensitivity sweeps, PyFluent rotating-wall boundary automation with read-back validation, and analytical-versus-Fluent torque comparison with configurable absolute/relative tolerances, final-window rotating-wall torque monitor stability assessment, and a structured Fluent live-validation evidence manifest | Constant-property oil, laminar model, boundary setup, steady solve, analytical pressure comparison, and named-zone validation; live Fluent run remains unverified |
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
    python -m pip install -e ".[web]"

The Ansys extras require a separately installed and licensed Ansys product. Installing the Python package does not install Ansys Mechanical or Fluent.

## Licensing scope

Apache License 2.0 applies only to project-owned Python source modules under
`src/bearing_toolkit/` that carry the Apache SPDX identifier, subject to confirmation
that the project has rights to each contribution. It does not apply to documentation,
the synthetic workflow sample, generated reports, or
`simulation/ansys_workflows.py`. The latter has separate PyMechanical MIT attribution
in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). See
[`docs/LICENSE_DECISION.md`](docs/LICENSE_DECISION.md) for scope and unresolved
provenance decisions. Including license texts in a distribution does not assign one
license to every file in that distribution.

## Command-line interface

Check the installed version and inspect Fluent prerequisites without starting a solver:

    bearing-toolkit --version
    bearing-toolkit preflight --output reports/fluent-preflight.json

Run the integrated analytical workflow from a JSON configuration:

    bearing-toolkit workflow examples/workflows/bearing_workflow.json --output reports/bearing-workflow.json

The example uses synthetic geometry and illustrative lubricant values. The report
includes analytical estimates and mesh-preparation metadata; it always records that
no live Fluent solve was run. The same commands are available with
`python -m bearing_toolkit`. Configuration sections and exit codes are documented in
[`docs/cli.md`](docs/cli.md).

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

## Run an Ansys-independent analytical pipe benchmark

No Ansys installation is required for the analytical benchmark:

    python examples/cfd/run_analytical_benchmark.py --output reports/pipe_benchmark.csv

The default sweep evaluates 27 combinations of pipe diameter, length, and oil flow rate. Points outside the configured laminar Reynolds-number range are retained but are not assigned a laminar pressure-drop result. See `docs/methodology/analytical_laminar_benchmark.md` for equations, assumptions, and verification invariants.

## Evaluate lubricant viscosity versus temperature

The two-point ASTM D341 / Walther model uses measured kinematic viscosity at two temperatures. The supplied values in this example are illustrative; replace them with lubricant supplier or laboratory data:

    python examples/cfd/run_temperature_sensitivity.py

The model interpolates only inside the supplied temperature interval and can provide a temperature-specific `LubricantProperties` instance for the existing pipe-flow calculations. See `docs/methodology/viscosity_temperature.md` for assumptions and limitations.

## Run a steady thermal-hydraulic oil-passage estimate

This reduced-order Python model couples an oil energy balance, cylindrical wall conduction, external convection, temperature-dependent viscosity, and laminar pressure loss:

    python examples/cfd/run_thermo_hydraulic_pipe.py

It does not require Ansys. The example uses illustrative oil data and thermal boundary conditions; see `docs/methodology/thermo_hydraulic_coupling.md` for equations and limitations. It is not a conjugate heat-transfer CFD simulation.

## Simulate transient lubricant temperature

Run the Ansys-independent lumped-capacitance thermal model:

    python examples/cfd/run_transient_oil_thermal.py

The model advances the oil energy balance with an analytical time-step update and evaluates ASTM D341 viscosity and density at every time point. Oil data and heat-transfer inputs are illustrative; see `docs/methodology/transient_lubricant_thermal.md`. This is a lumped thermal estimate, not a spatial bearing or CFD model.

## Prepare a rotating-wall oil-gap CFD case

Create a rotating-wall case specification and first-order Couette estimates without launching Ansys:

    python examples/cfd/prepare_rotating_wall_case.py

The preparation output includes rotor surface speed, gap Reynolds number, nominal shear stress, estimated viscous dissipation, axis information, and a Fluent setup checklist. It does not automatically configure Fluent; see `docs/methodology/rotating_wall_case_preparation.md` for scope and assumptions.

## Configure rotating-wall boundaries in Fluent

For an existing Fluent-compatible mesh containing `rotor-wall` and `housing-wall` zones:

    python examples/cfd/configure_fluent_rotating_wall.py bearing_gap.msh.h5

This launches Fluent, applies the rotating-wall and stationary-wall settings, and reads them back for validation. It does not initialize or solve the case. See `docs/methodology/fluent_rotating_wall_automation.md` and verify settings against the installed Fluent release before solving.

## Assess rotating-wall torque monitor stability

After exporting a rotor-wall torque history from Fluent, assess the final monitor window without launching Ansys:

    python examples/cfd/assess_rotating_wall_torque_history.py

Replace the illustrative samples in the example with the signed torque history from the rotor wall, using one consistent torque axis and origin. The assessment checks final-window peak-to-peak variation and sign consistency; it does not prove physical correctness or mesh independence. See `docs/methodology/rotating_wall_torque_history.md`.

## Generate and import a Fluent-compatible pipe mesh

Generate a GAMBIT Neutral mesh with Gmsh physical groups:

    python examples/cfd/generate_pipe_mesh.py pipe.neu

The neutral export includes the fluid volume group and named inlet, outlet, and wall boundary sets. Install the optional Gmsh dependency with `python -m pip install -e ".[cfd-mesh]"`.

On a machine with Ansys Fluent installed and licensed, validate the exported mesh:

    python examples/cfd/validate_fluent_pipe_mesh.py pipe.neu --output reports/mesh_check.json

Run a non-destructive Fluent environment preflight and save a JSON diagnostic report:

    python examples/cfd/diagnose_fluent.py --mesh pipe.neu --output reports/fluent_diagnostics.json

Then run the laminar pipe case and optionally save a JSON result report:

    python examples/cfd/run_laminar_pipe.py pipe.neu --output reports/pipe_result.json --csv-output reports/pipe_result.csv

A Fluent-native CFF file (`.msh.h5`) is also accepted. A Gmsh `.msh` file is not accepted directly. The example uses illustrative oil and pipe inputs; see `docs/methodology/laminar_pipe_cfd.md` before adapting them. GitHub CI uses mocked Fluent sessions and does not launch Ansys.

## Development and tests

    python -m pytest
    ruff check src tests

Use `export_simulation_report()` to export pipe results, acceptance assessments, and convergence assessments as versioned JSON or flattened CSV. The test suite uses analytical identities, limiting cases, input-validation checks, and a live Gmsh neutral-export integration test. Ansys Fluent still requires separate environment-level validation; passing CI does not imply that a live Fluent solver run has been completed.

## Assess a rotating-wall torque monitor CSV

Export a rotor-wall torque monitor from Fluent as a CSV with `iteration` and `torque_nm` columns, then run:

    python examples/cfd/assess_rotating_wall_torque_csv.py reports/rotor_torque.csv

For custom headers, use `--iteration-column` and `--torque-column`. Torque values must be signed N m and iterations strictly increasing. The tool assesses the final history window; it does not launch Fluent or validate the physical model. See `docs/methodology/rotating_wall_torque_csv.md`.

## Validate torque against the analytical Couette estimate

Combine the monitor stability check with an analytical torque comparison:

    python examples/cfd/validate_rotating_wall_torque_csv.py reports/rotor_torque.csv --analytical-torque-nm 0.121

Overall acceptance requires both checks to pass. Configure the monitor window and comparison tolerances explicitly when needed. Add `--output reports/torque-validation.json` to save a versioned JSON report, or use a `.csv` extension for a flattened CSV report. This remains an analytical screening workflow, not live Fluent validation. See `docs/methodology/rotating_wall_torque_validation_workflow.md`.

## Check the Fluent installation without launching a solver

Run a non-invasive prerequisite check and save a JSON report:

    python examples/cfd/preflight_fluent_environment.py --output reports/fluent-preflight.json

The check reports Python and PyFluent versions, the Fluent executable, and the presence of common license environment-variable names. It never prints license values, launches Fluent, or acquires a license. A positive result is not proof that a license server or solver is operational. See `docs/methodology/fluent_environment_preflight.md`.

## Record Fluent validation evidence

Create and export a structured metadata manifest for a rotating-wall Fluent run using `RotatingWallFluentEvidenceManifest` and `export_simulation_report()`. A metadata-only manifest defaults to `live_solver_run_completed=False`. The manifest records declarations; it does not verify file contents or prove a live Fluent run. See `docs/methodology/rotating_wall_fluent_evidence.md`.

## Engineering limitations

The current models are preliminary and intentionally bounded. They do not constitute a complete bearing design, elastohydrodynamic lubrication (EHL) solver, multiphase oil-air model, or validated rotating-bearing CFD workflow. Refer to the theory and methodology notes for each model's assumptions and exclusions.

See [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) for the supported Python target and optional-tool evidence, and [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) for release validation steps.

## Roadmap

The project is organized into deliverable-based milestones from analytical foundations through live Fluent validation and coupled bearing workflows. See [`docs/ROADMAP.md`](docs/ROADMAP.md) for objectives, sub-milestones, acceptance criteria, and execution rules. The version checklist below is the implementation history and near-term release sequence.

- [x] V0.11 — PyFluent session adapter
- [x] V0.12 — Lubricant properties and preliminary internal-flow calculations
- [x] V0.13 — Circular oil-feed passage and laminar pressure-drop verification
- [x] V0.14 — Gmsh mesh preparation for a straight circular oil-feed passage
- [x] V0.15 — PyFluent reader for native CFF mesh files
- [x] V0.16 — Automated laminar circular-pipe Fluent setup and analytical comparison workflow
- [x] V0.17 — Fluent mesh-zone inventory and preflight validation
- [x] V0.18 — Fluent-native mesh preflight runner with JSON diagnostics
- [x] V0.19 — Gmsh-to-Fluent GAMBIT Neutral mesh export and import path
- [x] V0.20 — CFD pressure-result sanity checks and JSON reporting
- [x] V0.21 — Fluent residual-monitor extraction and reporting
- [x] V0.22 — Post-solve residual and analytical-pressure acceptance assessment
- [x] V0.23 — Three-grid Richardson extrapolation and GCI assessment
- [x] V0.24 — Matched three-mesh Fluent study runner and JSON GCI report
- [x] V0.25 — Solver convergence, pressure-monitor stability, and mass-balance screening utilities
- [x] V0.26 — PyFluent report-monitor extraction and convergence assessment
- [x] V0.27 — Atomic JSON/CSV export for CFD results and convergence assessments
- [x] V0.28 — Automated Fluent pipe pressure and mass-flow report monitors
- [x] V0.29 — Pressure-drop derivation from matched Fluent inlet/outlet surface-pressure monitors
- [x] V0.30 — Live Fluent environment preflight diagnostics and JSON report
- [x] V0.31 — Strict cross-monitor iteration alignment and data-length validation for Fluent convergence assessment
- [x] V0.32 — Ansys-independent analytical laminar pipe benchmark and parametric scaling tests
- [x] V0.33 — ASTM D341 lubricant viscosity-temperature interpolation and flow sensitivity integration
- [x] V0.34 — Steady thermo-hydraulic pipe coupling with temperature-dependent oil viscosity
- [x] V0.35 — Lumped transient lubricant thermal response with temperature-dependent properties
- [x] V0.36 — Rotating-wall Couette case preparation and viscous dissipation estimates
- [x] V0.37 — PyFluent rotating/stationary wall boundary-condition automation (mock-tested)
- [x] V0.38 — Rotating-wall setting read-back validation and diagnostic report (mock-tested)
- [x] V0.39 — Ansys-independent rotating-wall viscous torque estimate and torque/power consistency checks
- [x] V0.40 — Rotating-wall sensitivity study across clearance, speed, and lubricant temperature
- [x] V0.41 — Ansys-independent rotating-wall torque comparison and tolerance assessment
- [x] V0.42 — Final-window rotating-wall torque monitor stability assessment
- [x] V0.43 — CSV import and validation for Fluent rotating-wall torque monitor histories
- [x] V0.44 — Integrated CSV torque-monitor stability and analytical Couette comparison workflow
- [x] V0.45 — Versioned JSON/CSV export for integrated rotating-wall torque validation reports
- [x] V0.46 — Structured rotating-wall Fluent validation evidence manifest and JSON/CSV export
- [x] V0.50 — CSV vibration analysis, time-domain condition indicators, FFT spectrum and bearing-frequency overlays\n- [ ] V0.47 — Live rotating-wall Fluent validation on an installed Ansys release

## License

The [Apache License 2.0](LICENSE) applies only to Python source modules under
`src/bearing_toolkit/` that carry an
`SPDX-License-Identifier: Apache-2.0` identifier, subject to confirmation that the
project has the right to license each contribution. Documentation, workflow sample
data, generated reports, and external assets are excluded pending separate provenance
and licensing review. This license does not grant rights to those excluded materials;
their existing rights and any applicable third-party terms continue to apply. The PyMechanical-derived portion of simulation/ansys_workflows.py is separately attributed under MIT terms in THIRD_PARTY_NOTICES.md; that module remains outside the Apache-2.0 grant. See
[the licensing scope and audit](docs/LICENSE_DECISION.md).


## Analyze vibration signals in the web workspace

Open the [Bearing Engineering Studio](https://ducanh1105-da.github.io/BearingEngineeringToolkit/)
and select **Vibration**. Upload a CSV containing either one signal column or two
columns (time in seconds, signal). The API calculates time-domain indicators and a
window-corrected FFT spectrum. Calculate bearing characteristic frequencies in the
Bearing analysis module first to enable their reference overlays in the vibration plot.
The web analysis requires the hosted Python API; it does not persist uploaded files.
See [the signal-processing method and limitations](docs/methodology/vibration_signal_analysis.md).


## CFD and mesh web workspaces

Start the API with the web and mesh-inspection dependencies installed:

    python -m pip install -e ".[web]"
    uvicorn bearing_toolkit.web_api:app --reload

The CFD workspace provides analytical pipe and rotating-gap benchmarks, boundary
metadata preflight, solver capability disclosure and post-processing for exported
field CSV files. The Mesh workspace can generate a straight circular-pipe volume mesh
with Gmsh and export MSH or GAMBIT Neutral (.neu) for local Fluent import; generation
is bounded by an estimated 300,000-element budget. The mesh workspace accepts MSH, VTU, VTK, UNV, Abaqus INP, MED and
XDMF files for bounded wireframe viewing, node/element and physical-group summaries,
triangle/tetra quality screening and refinement planning.

See [CFD and Mesh Web Workspaces](docs/methodology/cfd_mesh_web_workspaces.md) for
API routes, equations, supported formats, upload limits and verification boundaries.
The hosted API does not execute Fluent. A separately authenticated local Ansys agent
is required for interactive licensed solver execution.
