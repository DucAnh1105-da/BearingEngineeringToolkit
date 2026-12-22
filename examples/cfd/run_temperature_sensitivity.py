"""Compare a lubricant's laminar pipe flow over its viscosity data range."""

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    run_laminar_pipe_parametric_study,
)


def main() -> None:
    base_oil = LubricantProperties(
        name="Illustrative mineral oil",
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

    for temperature_c in (40.0, 60.0, 80.0, 100.0):
        state = oil_model.evaluate(temperature_c)
        oil = oil_model.lubricant_properties_at(temperature_c)
        point = run_laminar_pipe_parametric_study(
            lubricant=oil,
            diameters_m=[0.01],
            lengths_m=[0.5],
            volumetric_flow_rates_m3_s=[1.0e-6],
        ).points[0]
        print(
            f"T={temperature_c:5.1f} °C | "
            f"nu={state.kinematic_viscosity_cst:8.3f} cSt | "
            f"mu={state.dynamic_viscosity_pa_s:.6f} Pa·s | "
            f"rho={state.density_kg_m3:.2f} kg/m³ | "
            f"Re={point.reynolds_number:8.3f} | "
            f"dp={point.pressure_drop_pa:.3f} Pa"
        )


if __name__ == "__main__":
    main()
