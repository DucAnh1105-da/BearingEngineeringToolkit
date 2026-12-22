"""Configure and verify rotating/stationary wall boundaries in Fluent."""

import argparse

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    RotatingWallCaseConfig,
    prepare_rotating_wall_case,
)
from bearing_toolkit.simulation import (
    FluentSession,
    FluentSessionConfig,
    configure_rotating_wall_boundaries,
    validate_rotating_wall_configuration,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", help="Fluent CFF .msh.h5 or GAMBIT Neutral .neu mesh")
    parser.add_argument("--processors", type=int, default=2)
    args = parser.parse_args()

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
    preparation = prepare_rotating_wall_case(config)

    with FluentSession(FluentSessionConfig(processor_count=args.processors)) as session:
        session.read_fluent_mesh(args.mesh)
        applied = configure_rotating_wall_boundaries(session, preparation)
        report = validate_rotating_wall_configuration(session, preparation)
        print(f"Read-back validation: {'PASSED' if report.passed else 'FAILED'}")
        for check in report.checks:
            print(f"  {check.name}: {'PASS' if check.passed else 'FAIL'}")
        if not report.passed:
            raise RuntimeError(
                "Fluent rotating-wall settings did not match the requested configuration"
            )
        print(f"Configured rotating wall: {applied.rotating_wall_zone_name}")
        print(f"Configured stationary wall: {applied.stationary_wall_zone_name}")
        print(f"Angular velocity: {applied.angular_velocity_rad_s:.6g} rad/s")
        print("No initialization or solver iterations were run.")


if __name__ == "__main__":
    main()
