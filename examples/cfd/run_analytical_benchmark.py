"""Run an Ansys-independent analytical laminar pipe parameter sweep.

Usage:
    python examples/cfd/run_analytical_benchmark.py --output reports/pipe_benchmark.csv
"""

import argparse
import csv
from pathlib import Path

from bearing_toolkit.cfd import (
    LubricantProperties,
    run_laminar_pipe_parametric_study,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional CSV output path")
    args = parser.parse_args()

    oil = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    study = run_laminar_pipe_parametric_study(
        lubricant=oil,
        diameters_m=[0.008, 0.010, 0.012],
        lengths_m=[0.25, 0.50, 0.75],
        volumetric_flow_rates_m3_s=[0.5e-6, 1.0e-6, 1.5e-6],
    )

    print(f"Operating points: {len(study.points)}")
    print("Laminar points:", sum(p.regime == "laminar" for p in study.points))
    print(
        "Outside laminar range:",
        sum(p.regime != "laminar" for p in study.points),
    )
    for point in study.points:
        pressure = (
            f"{point.pressure_drop_pa:.6g} Pa"
            if point.pressure_drop_pa is not None
            else "not evaluated"
        )
        print(
            f"D={point.diameter_m:.4f} m, L={point.length_m:.3f} m, "
            f"Q={point.volumetric_flow_rate_m3_s:.3e} m^3/s, "
            f"Re={point.reynolds_number:.3f}, "
            f"regime={point.regime}, dp={pressure}"
        )

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=[
                    "diameter_m",
                    "length_m",
                    "volumetric_flow_rate_m3_s",
                    "mean_velocity_m_s",
                    "reynolds_number",
                    "regime",
                    "pressure_drop_pa",
                    "wall_shear_stress_pa",
                ],
            )
            writer.writeheader()
            for point in study.points:
                writer.writerow(
                    {
                        "diameter_m": point.diameter_m,
                        "length_m": point.length_m,
                        "volumetric_flow_rate_m3_s": point.volumetric_flow_rate_m3_s,
                        "mean_velocity_m_s": point.mean_velocity_m_s,
                        "reynolds_number": point.reynolds_number,
                        "regime": point.regime,
                        "pressure_drop_pa": point.pressure_drop_pa,
                        "wall_shear_stress_pa": point.wall_shear_stress_pa,
                    }
                )
        print(f"CSV written to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
