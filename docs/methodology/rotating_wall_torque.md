# V0.39 — Rotating-Wall Torque and Power-Balance Estimate

## Purpose and scope

This milestone extends the Ansys-independent narrow-gap Couette preparation model with an estimated rotor viscous torque. The result provides a first-order mechanical quantity that can later be compared with the torque reported by a Fluent solution. It is not a live solver validation.

## Governing relations

For a concentric inner rotor of radius R and axial length L, a stationary outer wall, radial clearance g, angular-speed magnitude |Ω|, and Newtonian lubricant dynamic viscosity μ:

    U = |Ω| R
    gamma_dot = U / g
    tau_w = μ gamma_dot
    A_rotor = 2 π R L
    T_viscous = tau_w A_rotor R
    P_viscous = tau_w U A_rotor = T_viscous |Ω|

The torque estimate is therefore:

    T_viscous = 2 π μ |Ω| R^3 L / g

The implementation calculates torque from the wall-shear moment and dissipation from shear work over the rotor surface. A test independently checks the mechanical power identity P = T |Ω|. At zero angular speed, both torque and dissipation are zero.

The reported torque is a non-negative magnitude. The signed angular velocity remains available in the preparation record to preserve rotation direction.

## Run the example

    python examples/cfd/prepare_rotating_wall_case.py

The output includes surface speed, gap Reynolds number, nominal wall shear, estimated rotor torque, and viscous dissipation. The oil data and geometry in the example are illustrative.

## Verification and interpretation

The unit tests check:
- torque from wall-shear force multiplied by rotor radius;
- consistency between viscous dissipation and torque times angular-speed magnitude;
- zero-speed behavior;
- invariance of torque magnitude and dissipation under reversal of rotation direction.

For a future Fluent comparison, use a consistent torque axis, wall zone, sign convention, and reference origin. A discrepancy is not automatically a solver error: pressure forces, end faces, nonuniform gaps, thermal viscosity variation, turbulence, and other modeled physics can change the integrated torque.

## Assumptions and limitations

- Concentric cylinders and a narrow, uniform radial clearance.
- Inner cylinder rotates; outer cylinder is stationary.
- Newtonian lubricant with properties evaluated at one representative temperature.
- Linear laminar Couette velocity profile across the gap.
- No pressure-driven flow, eccentricity, axial leakage, end effects, or cavitation.
- The estimate is a first-order Couette baseline, not a full bearing torque or power-loss model.
- It does not validate a Fluent mesh, boundary conditions, solver settings, or physical model.
