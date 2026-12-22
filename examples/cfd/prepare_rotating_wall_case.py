"""Prepare a rotating-wall oil-gap case specification without launching Fluent."""

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    RotatingWallCaseConfig,
    prepare_rotating_wall_case,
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
    config = RotatingWallCaseConfig(
        lubricant_model=model,
        lubricant_temperature_k=333.15,
        inner_radius_m=0.05,
        radial_gap_m=0.001,
        axial_length_m=0.1,
        angular_velocity_rad_s=100.0,
        rotating_wall_zone_name="rotor-wall",
        stationary_wall_zone_name="housing-wall",
    )
    result = prepare_rotating_wall_case(config)

    print(f"Rotor surface speed: {result.rotor_surface_speed_m_s:.3f} m/s")
    print(f"Gap Reynolds number: {result.gap_reynolds_number:.1f}")
    print(f"Nominal wall shear: {result.nominal_wall_shear_stress_pa:.2f} Pa")
    print(f"Estimated rotor torque: {result.estimated_viscous_torque_nm:.5f} N m")
    print(
        "Estimated Couette dissipation: "
        f"{result.estimated_viscous_dissipation_w:.4f} W"
    )
    print("\nFluent setup checklist:")
    for item in result.fluent_setup_requirements:
        print(f"- {item}")


if __name__ == "__main__":
    main()
