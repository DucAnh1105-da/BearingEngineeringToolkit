# V0.35 — Transient Lubricant Thermal Response

## Purpose

The lumped-capacitance model simulates the temperature history of a well-mixed oil inventory under a constant heat input and heat exchange with a fixed ambient environment. ASTM D341 viscosity and the density correction are evaluated at each reported time point.

This is an Ansys-independent reduced-order thermal model, not a spatially resolved bearing or CFD simulation.

## Governing equation

For oil mass m, specific heat cp, prescribed heat input P_in, and overall thermal conductance UA:

    m * cp * dT/dt = P_in - UA * (T - T_ambient)

For constant coefficients over a time step Δt, the exact update is:

    T_eq = T_ambient + P_in / UA
    T_(n+1) = T_eq + (T_n - T_eq) * exp(-UA * Δt / (m * cp))

When UA is zero, the limiting solution is:

    T_(n+1) = T_n + P_in * Δt / (m * cp)

The implementation uses these analytical updates rather than explicit Euler integration. Therefore, it does not have the explicit-Euler thermal stability restriction. It still samples the transient at the user-selected time step.

## Temperature-dependent properties

At each time point, the temperature-dependent lubricant model returns:
- Kinematic viscosity (m²/s)
- Dynamic viscosity (Pa·s)
- Density (kg/m³)

The model rejects a transient that leaves the measured viscosity-temperature interval. It does not extrapolate lubricant properties.

## Example

Run:

    python examples/cfd/run_transient_oil_thermal.py

The oil properties and thermal boundary inputs in the example are illustrative. Replace them with measured or supplier data and defensible estimates of oil mass, heat input, and thermal conductance.

## Assumptions and exclusions

- Well-mixed lumped oil inventory with no spatial temperature gradients.
- Constant oil mass and specific heat.
- Constant thermal conductance and ambient temperature.
- Constant prescribed heat input over the simulation duration.
- Temperature-dependent viscosity and density; thermal conductivity and heat capacity remain constant.
- No fluid residence-time model, advection, bearing contact heat generation model, rotating-wall shear, phase change, or coupling to a spatial CFD/FE solver.

The result is a first-order thermal response estimate for sensitivity studies. It does not validate a real bearing thermal system or replace conjugate heat-transfer analysis.
