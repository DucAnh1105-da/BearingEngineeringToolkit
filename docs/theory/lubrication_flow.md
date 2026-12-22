# Preliminary Lubrication-Flow Model

## Scope

This module provides first-order calculations for a stationary internal-flow passage. It is intended for hand checks and for preparing inputs to later CFD models. It is not a bearing lubrication solver.

## Governing equations

For volumetric flow rate $Q$ and cross-sectional area $A$, the mean velocity is

\[
V = \frac{Q}{A}.
\]

For a non-circular passage, the hydraulic diameter is

\[
D_h = \frac{4A}{P_w},
\]

where $P_w$ is the wetted perimeter.

The Reynolds number based on hydraulic diameter is

\[
Re = \frac{\rho V D_h}{\mu},
\]

where $\rho$ is density and $\mu$ is dynamic viscosity. The mass flow rate is

\[
\dot{m} = \rho Q.
\]

## SI inputs

| Quantity | Symbol | SI unit |
|---|---:|---|
| Density | $\rho$ | kg/m³ |
| Dynamic viscosity | $\mu$ | Pa·s |
| Specific heat capacity | $c_p$ | J/(kg·K) |
| Thermal conductivity | $k$ | W/(m·K) |
| Cross-sectional area | $A$ | m² |
| Wetted perimeter | $P_w$ | m |
| Volumetric flow rate | $Q$ | m³/s |
| Mean velocity | $V$ | m/s |
| Hydraulic diameter | $D_h$ | m |
| Reynolds number | $Re$ | dimensionless |
| Mass flow rate | $\dot{m}$ | kg/s |

## Assumptions and limitations

- Steady, incompressible flow.
- Newtonian lubricant with constant properties evaluated at one representative temperature.
- A known, uniform cross-sectional area and wetted perimeter.
- No rotating-wall, centrifugal, cavitation, aeration, thermal coupling, or pressure-loss model.
- Hydraulic-diameter Reynolds number is a preliminary characterization for non-circular passages; it does not establish a validated transition criterion for bearing cavities or thin lubricant films.

## Verification example

For a circular passage with diameter 10 mm, $A=\pi D^2/4$ and $P_w=\pi D$, so $D_h=D=0.01$ m. The unit test checks this identity and independently evaluates velocity, Reynolds number, and mass flow rate for a synthetic lubricant. The synthetic values are software-test inputs, not a lubricant datasheet or design recommendation.

## Next modeling step

The next stage should define a simplified bearing oil-feed passage geometry and pressure-driven flow boundary conditions, then verify a small CFD case against a hand calculation before adding rotating components or bearing-specific effects.
