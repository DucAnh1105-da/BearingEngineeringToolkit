"""Run an Ansys-independent rotating-wall Couette sensitivity sweep."""

import argparse
import csv
from pathlib import Path

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    RotatingWallCaseConfig,
    run_rotating_wall_sensitivity_study,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/rotating_wall_sensitivity.csv"),
        help="CSV output path",
    )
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
    base = RotatingWallCaseConfig(
        lubricant_model=model,
        lubricant_temperature_k=333.15,
        inner_radius_m=0.05,
        radial_gap_m=0.001,
        axial_length_m=0.1,
        angular_velocity_rad_s=100.0,
    )
    points = run_rotating_wall_sensitivity_study(
        base,
        radial_gaps_m=(0.0005, 0.00075, 0.001),
        angular_velocities_rad_s=(50.0, 100.0, 150.0),
        lubricant_temperatures_k=(323.15, 333.15, 353.15),
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "lubricant_temperature_k",
        "dynamic_viscosity_pa_s",
        "radial_gap_m",
        "angular_velocity_rad_s",
        "estimated_viscous_torque_nm",
        "estimated_viscous_dissipation_w",
        "gap_reynolds_number",
    ]
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for point in points:
            writer.writerow({name: getattr(point, name) for name in fieldnames})

    print(f"Cases evaluated: {len(points)}")
    print(f"CSV report: {args.output}")
    print("\nSample results:")
    for point in points[:5]:
        print(
            f"T={point.lubricant_temperature_k:.2f} K, "
            f"gap={point.radial_gap_m * 1e3:.3f} mm, "
            f"speed={point.angular_velocity_rad_s:.1f} rad/s, "
            f"torque={point.estimated_viscous_torque_nm:.6f} N m, "
            f"power={point.estimated_viscous_dissipation_w:.4f} W"
        )


if __name__ == "__main__":
    main()