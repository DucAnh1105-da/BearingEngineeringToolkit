# V0.32 — Analytical Laminar Pipe Benchmark

## Purpose

Provide a repeatable, Ansys-independent benchmark for the toolkit's straight circular-pipe lubrication model. The sweep varies pipe diameter, pipe length, and volumetric flow rate and records both laminar and out-of-range operating points.

## Governing equations

For a circular pipe with cross-sectional area A = pi D^2/4, mean velocity and Reynolds number are

    u_mean = Q/A
    Re = rho * u_mean * D / mu

For steady, fully developed, Newtonian laminar flow, Hagen–Poiseuille pressure loss is

    delta_p = 128 * mu * L * Q / (pi * D^4)

The corresponding wall shear stress is

    tau_w = delta_p * D / (4 * L)

The conventional Re < 2300 criterion is used as a configurable screening threshold, not as a universal sharp transition. Points at or above the threshold are retained in the study with regime `outside_laminar_range`; the toolkit deliberately does not apply a turbulent correlation in this release.

## API

    from bearing_toolkit.cfd import (
        LubricantProperties,
        run_laminar_pipe_parametric_study,
    )

    oil = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )

    study = run_laminar_pipe_parametric_study(
        lubricant=oil,
        diameters_m=[0.008, 0.010, 0.012],
        lengths_m=[0.25, 0.50, 0.75],
        volumetric_flow_rates_m3_s=[0.5e-6, 1.0e-6, 1.5e-6],
    )

    for point in study.points:
        print(point.regime, point.reynolds_number, point.pressure_drop_pa)

The returned point count is the Cartesian product of the three input sequences. Each point contains geometry, flow rate, mean velocity, Reynolds number, regime, pressure drop, and wall shear stress. Pressure and shear are `None` outside the configured laminar range.

## Verification invariants

The automated tests check the analytical scaling relations:

- delta_p is proportional to L at fixed fluid, diameter, and flow rate.
- delta_p is proportional to Q at fixed fluid, diameter, and length.
- delta_p is proportional to D^-4 at fixed fluid, length, and flow rate.
- Higher-Reynolds-number points are not silently evaluated with the laminar formula.
- Empty, non-finite, zero, and negative sweep inputs are rejected.

## Assumptions and exclusions

This is an analytical verification tool, not a CFD solver. It assumes a straight, rigid, circular tube; steady incompressible Newtonian flow; constant lubricant properties; fully developed flow; and a stationary no-slip wall. It excludes entrance and exit effects, fittings, bends, elevation, heat transfer, temperature-dependent viscosity, cavitation, multiphase flow, and rotating bearing surfaces.

The benchmark can later serve as a reference for Fluent mesh and solver studies. Passing these analytical unit tests does not validate a mesh, turbulence model, boundary condition, or live Ansys solver.
