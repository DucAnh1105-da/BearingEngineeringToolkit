"""Load and preflight-check a Fluent-compatible circular pipe mesh.

Usage:
    python examples/cfd/validate_fluent_pipe_mesh.py path/to/pipe.neu or path/to/pipe.msh.h5
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)
from bearing_toolkit.simulation.mesh_diagnostics import validate_fluent_pipe_mesh


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mesh",
        help="Path to a Fluent CFF .msh.h5 or GAMBIT Neutral .neu mesh",
    )
    parser.add_argument("--cores", type=int, default=2)
    parser.add_argument("--fluid-zone", default="fluid")
    parser.add_argument("--inlet-zone", default="inlet")
    parser.add_argument("--outlet-zone", default="outlet")
    parser.add_argument("--wall-zone", default="wall")
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path for a JSON mesh-validation report",
    )
    args = parser.parse_args()

    with FluentSession.launch(
        FluentSessionConfig(processor_count=args.cores)
    ) as session:
        result = validate_fluent_pipe_mesh(
            session,
            args.mesh,
            fluid_zone_name=args.fluid_zone,
            inlet_zone_name=args.inlet_zone,
            outlet_zone_name=args.outlet_zone,
            wall_zone_name=args.wall_zone,
        )

    report = asdict(result)
    serialized = json.dumps(report, indent=2)
    print(serialized)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
        print(f"Report written to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
