"""Run and report the reference laminar oil-feed pipe case in Ansys Fluent.

Usage:
    python examples/cfd/run_laminar_pipe.py path/to/pipe.neu --output reports/pipe.json
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from bearing_toolkit.cfd import CircularOilFeedPassage, LubricantProperties
from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)
from bearing_toolkit.simulation.export import export_simulation_report\nfrom bearing_toolkit.simulation.laminar_pipe import (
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
    parser.add_argument("--cores", type=int, default=2)
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON report path",
    )
    parser.add_argument(\n        "--csv-output",\n        type=Path,\n        help="Optional flat CSV export of the CFD result",\n    )\n    args = parser.parse_args()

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

    with FluentSession.launch(
        FluentSessionConfig(processor_count=args.cores)
    ) as session:
        fluent_version = session.product_version
        result = run_laminar_pipe_case(session, args.mesh, config)

    report = {
        "fluent_version": fluent_version,
        "mesh_path": str(Path(args.mesh).expanduser().resolve()),
        "case": {
            "diameter_m": passage.diameter_m,
            "length_m": passage.length_m,
            "volumetric_flow_rate_m3_s": args.flow_rate,
            "iterations": args.iterations,
            "lubricant": asdict(oil),
        },
        "result": asdict(result),
        "checks": {
            "reynolds_below_2300": result.reynolds_number < 2300.0,
            "positive_pressure_drop": result.cfd_pressure_drop_pa > 0.0,
            "pressure_drop_relative_error_percent": result.relative_error_percent,
        },
        "convergence_note": (
            "A fixed iteration count was used. Residual convergence was not "
            "independently assessed by this baseline workflow."
        ),
    }
    serialized = json.dumps(report, indent=2, allow_nan=False)
    print(serialized)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
        print(f"Report written to: {args.output.resolve()}")\n    if args.csv_output is not None:\n        export_simulation_report(result, args.csv_output)\n        print(f"CSV result written to: {args.csv_output.resolve()}")


if __name__ == "__main__":
    main()
