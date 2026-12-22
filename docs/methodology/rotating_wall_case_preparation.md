# V0.36 — Rotating-Wall CFD Case Preparation

## Purpose and scope

This milestone prepares a rotating-wall oil-gap case specification and computes first-order narrow-gap estimates. It does not launch Fluent, edit a solver case, or claim a validated rotating-bearing CFD setup.

The intended geometry is a concentric inner rotor and stationary outer housing separated by a small, uniform radial oil clearance.

## Narrow-gap Couette estimates

For inner radius R, radial gap g, angular speed Ω, lubricant dynamic viscosity μ, and density ρ:

    U = |Ω| * R
    shear_rate = U / g
    tau_wall = μ * U / g
    q_double_prime = tau_wall * U
    A_rotor = 2*pi*R*L
    P_viscous = q_double_prime * A_rotor
    Re_gap = ρ * U * g / μ

Properties are evaluated from the ASTM D341 lubricant model at the supplied oil temperature. The angular-velocity sign is preserved in the preparation record; the surface-speed magnitude is used for shear and dissipation estimates.

## Example

Run:

    python examples/cfd/prepare_rotating_wall_case.py

The example returns a JSON-compatible preparation object and a Fluent setup checklist. It does not issue Fluent commands.

## Solver setup checklist

The preparation record includes requirements to:
- Assign rotating-wall motion to the rotor boundary.
- Define angular velocity, rotation axis, and axis origin.
- Keep the housing stationary.
- Select absolute or relative wall motion consistently with the reference frame.
- Enable energy before interpreting viscous heating.
- Inspect mesh quality and resolution across the clearance.
- Compare torque and heat balance with independent estimates.

The exact PyFluent boundary-condition API and solver-version-specific settings still require a separately validated implementation before automatic Fluent configuration is added.

## Assumptions and limitations

- Concentric cylinders and a narrow, uniform radial gap.
- Inner cylinder rotating; outer cylinder stationary.
- Newtonian oil with properties evaluated at one representative temperature.
- Linear laminar Couette velocity profile across the gap.
- No pressure-driven flow, eccentricity, axial leakage, end effects, or cavitation.
- The estimated dissipation is a reduced-order Couette value; it excludes other heat sources and losses.
- Gap Reynolds number is reported as a screening quantity, not as a universal transition criterion.

This is a case-preparation and analytical-estimate tool, not a full bearing lubrication model or a live Fluent validation.
