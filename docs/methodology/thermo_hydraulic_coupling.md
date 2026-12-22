# V0.34 — Steady Thermo-Hydraulic Lubrication Coupling

## Purpose

The `calculate_thermo_hydraulic_pipe_state` function couples a one-dimensional steady oil energy balance to the existing two-point ASTM D341 lubricant model. It predicts the outlet bulk temperature, evaluates oil properties at the mean bulk temperature, and reports Reynolds number, laminar pressure drop, and wall shear stress.

This is a reduced-order engineering model. It does not run Fluent and is not a conjugate heat-transfer simulation.

## Thermal model

For fully developed laminar flow in a circular tube with constant wall temperature, the model uses the classical constant Nusselt number:

    Nu = 3.66
    h_i = Nu * k_oil / D_i

The inner convection, cylindrical wall conduction, and outer convection resistances are combined in series:

    R_i = 1 / (h_i * 2*pi*r_i*L)
    R_w = ln(r_o/r_i) / (2*pi*k_w*L)
    R_o = 1 / (h_o * 2*pi*r_o*L)
    UA = 1 / (R_i + R_w + R_o)

The steady plug-flow energy equation with constant effective heat-capacity rate gives

    T_out = T_ambient + (T_in - T_ambient) * exp(-UA / (m_dot * cp))

The effective mass flow and oil properties are evaluated at the arithmetic mean bulk temperature. The outlet temperature is iterated until the configured tolerance is met.

The heat transfer is checked using the log-mean temperature difference (LMTD):

    Q = UA * (DeltaT_in - DeltaT_out) / ln(DeltaT_in / DeltaT_out)

and against the bulk energy change:

    Q_bulk = m_dot * cp * (T_in - T_out)

The reported energy residual is Q_bulk - Q_LMTD.

## Hydraulic model

At the converged mean temperature, the model evaluates density and dynamic viscosity from the lubricant temperature model. It then calculates Reynolds number and, only when below the configured laminar limit, applies Hagen–Poiseuille:

    Re = rho * u * D / mu
    delta_p = 128 * mu * L * Q_vol / (pi * D^4)
    tau_w = delta_p * D / (4 * L)

An operating point outside the laminar limit is rejected; no turbulent pressure-drop correlation is silently substituted.

## Python API

    from bearing_toolkit.cfd import (
        LubricantProperties,
        LubricantTemperatureModel,
        calculate_thermo_hydraulic_pipe_state,
    )

    oil = LubricantProperties(
        name="Reference oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.04,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    oil_model = LubricantTemperatureModel(
        base_properties=oil,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
    )
    result = calculate_thermo_hydraulic_pipe_state(
        lubricant_model=oil_model,
        inlet_temperature_k=333.15,
        ambient_temperature_k=313.15,
        volumetric_flow_rate_m3_s=1.0e-6,
        inner_diameter_m=0.010,
        length_m=0.50,
        wall_outer_diameter_m=0.012,
        wall_thermal_conductivity_w_mk=16.0,
        outer_convection_coefficient_w_m2k=25.0,
    )
    print(result.outlet_temperature_k, result.pressure_drop_pa)

The viscosity data and all geometry/thermal inputs above are illustrative. Use manufacturer or measured lubricant data and defensible wall and convection properties for an engineering study.

## Assumptions and exclusions

- Steady, incompressible, Newtonian oil flow in a straight circular passage.
- Fully developed laminar internal convection with Nu = 3.66.
- Constant oil specific heat and thermal conductivity.
- Constant wall thermal conductivity and external ambient temperature.
- Radial wall conduction only; no axial wall conduction.
- No viscous dissipation, entrance effects, fittings, bends, radiation, cavitation, air entrainment, or rotating-wall shear.
- Properties are evaluated at one representative mean bulk temperature; this is not a spatially resolved variable-property CFD solution.
- Viscosity is only evaluated inside the two supplied ASTM D341 data temperatures.
- Results are only returned as a valid laminar hydraulic state below the configured Reynolds screening limit.

## Verification

Tests cover energy-balance closure, insulated and equal-temperature limits, sensitivity to external convection, non-laminar rejection, and invalid geometry/iteration inputs. These analytical tests do not validate a real bearing oil circuit or a live Fluent solver.
