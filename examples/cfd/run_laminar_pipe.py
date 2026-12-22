"""Run the reference laminar oil-feed pipe case in Ansys Fluent.

Usage:
    python examples/cfd/run_laminar_pipe.py path/to/pipe.neu or path/to/pipe.msh.h5

The mesh must be a Fluent-native CFF mesh with zones named:
fluid, inlet, outlet, and wall.
"""

import argparse

from bearing_toolkit.cfd import CircularOilFeedPassage, LubricantProperties
from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)
from bearing_toolkit.simulation.laminar_pipe import (
    LaminarPipeCaseConfig,
    run_laminar_pipe_case,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mesh",
        help="Path to a Fluent CFF .msh.h5 or GAMBIT Neutral .neu mesh",
    )
    parser.add_argument("--flow-rate", type=float, default=1.0e-6, help="m^3/s")
    parser.add_argument("--iterations", type=int, default=300)
    args = parser.parse_args()

    oil = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    passage = CircularOilFeedPassage(diameter_m=0.01, length_m=0.5)
    config = LaminarPipeCaseConfig(
        passage=passage,
        lubricant=oil,
        volumetric_flow_rate_m3_s=args.flow_rate,
        iterations=args.iterations,
    )

    with FluentSession.launch(FluentSessionConfig(processor_count=2)) as session:
        result = run_laminar_pipe_case(session, args.mesh, config)

    print(f"Fluent iterations: {result.iterations}")
    print(f"Reynolds number: {result.reynolds_number:.4f}")
    print(f"Mean inlet velocity: {result.mean_velocity_m_s:.6f} m/s")
    print(f"CFD pressure drop: {result.cfd_pressure_drop_pa:.6f} Pa")
    print(
        "Analytical pressure drop: "
        f"{result.analytical_pressure_drop_pa:.6f} Pa"
    )
    print(f"Relative difference: {result.relative_error_percent:.3f} %")


if __name__ == "__main__":
    main()
