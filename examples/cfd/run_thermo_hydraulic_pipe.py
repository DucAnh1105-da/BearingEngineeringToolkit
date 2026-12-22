"""Run a steady thermal-hydraulic oil-passage example without Ansys."""

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    calculate_thermo_hydraulic_pipe_state,
)


def main() -> None:
    oil = LubricantProperties(
        name="Illustrative mineral oil",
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

    for external_h in (5.0, 25.0, 100.0):
        result = calculate_thermo_hydraulic_pipe_state(
            lubricant_model=oil_model,
            inlet_temperature_k=333.15,
            ambient_temperature_k=313.15,
            volumetric_flow_rate_m3_s=1.0e-6,
            inner_diameter_m=0.010,
            length_m=0.50,
            wall_outer_diameter_m=0.012,
            wall_thermal_conductivity_w_mk=16.0,
            outer_convection_coefficient_w_m2k=external_h,
        )
        print(
            f"h_outer={external_h:6.1f} W/(m^2 K) | "
            f"T_out={result.outlet_temperature_k - 273.15:7.3f} °C | "
            f"Re={result.reynolds_number:8.2f} | "
            f"dp={result.pressure_drop_pa:9.3f} Pa | "
            f"Q={result.heat_transfer_w:8.5f} W | "
            f"energy residual={result.energy_balance_residual_w:.3e} W | "
            f"iterations={result.iterations}"
        )


if __name__ == "__main__":
    main()
