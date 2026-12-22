# Rotating-Wall Couette Sensitivity Study

## Purpose

The sensitivity utility evaluates how the first-order rotating-wall torque estimate changes with radial clearance, angular velocity, and lubricant temperature. It is independent of Ansys and uses the same narrow-gap Couette model as the rotating-wall case-preparation function.

## Governing scaling

    T = 2 pi mu(T_oil) |Omega| R^3 L / g
    P = T |Omega|

Therefore, within this model:
- torque is linear in angular-speed magnitude;
- torque is inversely proportional to radial gap;
- torque varies with temperature through the ASTM D341 viscosity model;
- viscous dissipation is proportional to torque and angular-speed magnitude.

The Reynolds number is also returned for each point. It is a screening quantity, not proof that a Fluent solution will remain laminar.

## Run the study

    python examples/cfd/run_rotating_wall_sensitivity.py

The default example evaluates 27 cases (three temperatures, three radial gaps, and three angular speeds) and writes reports/rotating_wall_sensitivity.csv.

Change the tuples passed to the sensitivity function to evaluate another parameter range. Temperatures must remain inside the lubricant model's supplied viscosity-data interval.

## Python API

    from bearing_toolkit.cfd import run_rotating_wall_sensitivity_study

    points = run_rotating_wall_sensitivity_study(
        base_config,
        radial_gaps_m=(0.0005, 0.0010),
        angular_velocities_rad_s=(50.0, 100.0),
        lubricant_temperatures_k=(323.15, 343.15),
    )

The function returns an ordered tuple of RotatingWallSensitivityPoint records. Each record contains temperature, dynamic viscosity, radial gap, angular velocity, estimated torque, estimated viscous dissipation, and gap Reynolds number.

## Verification

Automated tests verify:
- full Cartesian-product case count and deterministic ordering;
- linear torque scaling with angular speed;
- inverse-gap torque scaling;
- temperature-dependent viscosity and torque trends;
- rejection of empty, non-finite, non-positive, or out-of-range sweep values.

## Limitations

This is a parameter study of a reduced analytical model, not a CFD parameter sweep. It assumes concentric cylinders, a narrow uniform gap, a stationary housing, Newtonian lubricant, and laminar Couette shear. It excludes pressure-driven flow, eccentricity, axial leakage, end effects, cavitation, and spatially varying temperature. Do not interpret it as a complete bearing friction or power-loss prediction.