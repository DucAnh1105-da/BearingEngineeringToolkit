# V0.33 — Temperature-Dependent Lubricant Properties

## Model

The module `bearing_toolkit.cfd.viscosity_temperature` implements a two-point ASTM D341 / Walther interpolation for kinematic viscosity. Inputs are two measured kinematic viscosities in centistokes (cSt) at two temperatures in degrees Celsius. The correlation uses absolute temperature:

    log10(log10(nu + 0.7)) = A - B * log10(T)

where nu is in cSt and T is in kelvin. The two supplied points determine A and B exactly.

Dynamic viscosity is calculated from

    mu(T) = rho(T) * nu(T)

where kinematic viscosity is converted from cSt to m^2/s. Density may be adjusted from the base-property reference density using a constant volumetric thermal-expansion coefficient:

    rho(T) = rho_ref / (1 + beta * (T - T_ref))

This density correction is a simple engineering approximation, not a substitute for measured density-versus-temperature data.

## Example

    from bearing_toolkit.cfd import (
        LubricantProperties,
        LubricantTemperatureModel,
        run_laminar_pipe_parametric_study,
    )

    base_oil = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.04,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )

    oil_model = LubricantTemperatureModel(
        base_properties=base_oil,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
        density_reference_temperature_c=40.0,
        volumetric_expansion_coefficient_per_k=0.0007,
    )

    oil_at_60_c = oil_model.lubricant_properties_at(60.0)
    study = run_laminar_pipe_parametric_study(
        lubricant=oil_at_60_c,
        diameters_m=[0.01],
        lengths_m=[0.5],
        volumetric_flow_rates_m3_s=[1.0e-6],
    )

## Scope and safeguards

- The model requires two ordered temperature points and viscosity that decreases with increasing temperature.
- Evaluation is restricted to the measured input temperature interval. Out-of-range requests raise `ValueError`; no extrapolation is performed.
- Specific heat and thermal conductivity are carried over unchanged from the base lubricant properties.
- Density uses a constant expansion coefficient and is not independently fitted.
- The oil is still treated as Newtonian, incompressible, and locally constant-property when passed into a flow calculation. A single flow calculation uses the properties evaluated at one selected temperature; it is not a coupled energy/viscosity solution.
- ASTM D341 suitability depends on the lubricant and data range. Use supplier or laboratory viscosity data at two temperatures; the sample values in the example are illustrative only.

## Verification

Tests verify exact recovery of the two viscosity input points, monotonic viscosity and density trends for the example data, compatibility with the existing `LubricantProperties` model, and rejection of invalid or out-of-range inputs.
