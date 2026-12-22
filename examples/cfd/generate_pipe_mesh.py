"""Generate a GAMBIT Neutral pipe mesh for direct Fluent import.

Usage:
    python examples/cfd/generate_pipe_mesh.py pipe.neu
"""

import argparse
from pathlib import Path

from bearing_toolkit.cfd import (
    CircularOilFeedPassage,
    CircularPipeMeshConfig,
    generate_circular_pipe_neutral_mesh,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Output GAMBIT Neutral .neu file")
    parser.add_argument("--diameter", type=float, default=0.01, help="Pipe diameter (m)")
    parser.add_argument("--length", type=float, default=0.5, help="Pipe length (m)")
    parser.add_argument(
        "--mesh-size", type=float, default=0.002, help="Target global mesh size (m)"
    )
    args = parser.parse_args()

    config = CircularPipeMeshConfig(
        passage=CircularOilFeedPassage(
            diameter_m=args.diameter,
            length_m=args.length,
        ),
        target_size_m=args.mesh_size,
    )
    result = generate_circular_pipe_neutral_mesh(config, args.output)

    print(f"Neutral mesh: {result.output_path}")
    print(f"Nodes: {result.node_count}")
    print(f"Volume elements: {result.volume_element_count}")
    print(
        "Boundary surfaces: "
        f"inlet={result.inlet_surface_count}, "
        f"outlet={result.outlet_surface_count}, "
        f"wall={result.wall_surface_count}"
    )


if __name__ == "__main__":
    main()
