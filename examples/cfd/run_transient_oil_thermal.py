"""Simulate a lumped transient temperature history for a lubricant inventory."""

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    simulate_lubricant_transient_temperature,
)


def main() -> None:
    oil = LubricantProperties(
        name="Illustrative mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.04,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    model = LubricantTemperatureModel(
        base_properties=oil,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
    )
    result = simulate_lubricant_transient_temperature(
        lubricant_model=model,
        initial_temperature_k=333.15,
        ambient_temperature_k=313.15,
        oil_mass_kg=0.5,
        heat_input_w=15.0,
        thermal_conductance_w_k=0.8,
        duration_s=600.0,
        time_step_s=10.0,
    )

    print("Time (s) | Oil temperature (°C) | Dynamic viscosity (Pa·s)")
    for point in result.points[::5]:
        print(
            f"{point.time_s:8.1f} | "
            f"{point.temperature_k - 273.15:20.3f} | "
            f"{point.dynamic_viscosity_pa_s:23.6e}"
        )


if __name__ == "__main__":
    main()
