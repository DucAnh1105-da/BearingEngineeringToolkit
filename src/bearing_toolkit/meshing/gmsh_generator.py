# SPDX-License-Identifier: Apache-2.0
"""Optional Gmsh OpenCASCADE mesh generator for a simplified bearing assembly.

Gmsh is imported lazily so the analytical package remains usable without it.
"""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry.bearing_assembly import build_simplified_bearing_layout


@dataclass(frozen=True, slots=True)
class MeshGenerationResult:
    """Summary of a generated Gmsh mesh."""

    output_path: Path
    volume_count: int


def generate_simplified_bearing_mesh(
    bearing: BearingGeometry,
    output_path: str | Path,
    mesh_size_m: float,
) -> MeshGenerationResult:
    """Generate a 3D tetrahedral mesh of simplified rings and spherical balls.

    The geometry excludes raceway grooves, cage, seals, fillets, and realistic
    contact patches. It is intended for CAD/meshing pipeline development only.
    """
    if (
        isinstance(mesh_size_m, bool)
        or not isinstance(mesh_size_m, (int, float))
        or not isfinite(mesh_size_m)
        or mesh_size_m <= 0.0
    ):
        raise ValueError("mesh_size_m must be a finite positive value")

    try:
        import gmsh
    except ImportError as exc:
        raise ImportError(
            "Gmsh Python API is required. Install Gmsh and ensure its Python module is available."
        ) from exc

    layout = build_simplified_bearing_layout(bearing)
    target = Path(output_path)
    if target.suffix.lower() != ".msh":
        raise ValueError("output_path must use the .msh extension")
    target.parent.mkdir(parents=True, exist_ok=True)

    initialized_here = not gmsh.isInitialized()
    if initialized_here:
        gmsh.initialize()

    try:
        gmsh.model.add("simplified_bearing_assembly")
        gmsh.option.setNumber("General.Terminal", 1)
        gmsh.option.setNumber("Mesh.MeshSizeMin", float(mesh_size_m))
        gmsh.option.setNumber("Mesh.MeshSizeMax", float(mesh_size_m))

        width = layout.width_m
        bore_radius = bearing.bore_diameter_m / 2.0
        outside_radius = bearing.outside_diameter_m / 2.0
        inner_outer = layout.inner_ring_outer_radius_m
        outer_inner = layout.outer_ring_inner_radius_m

        inner_outer_tag = gmsh.model.occ.addCylinder(
            0.0, 0.0, 0.0, 0.0, 0.0, width, inner_outer
        )
        inner_bore_tag = gmsh.model.occ.addCylinder(
            0.0, 0.0, -mesh_size_m, 0.0, 0.0, width + 2.0 * mesh_size_m, bore_radius
        )
        inner_ring, _ = gmsh.model.occ.cut(
            [(3, inner_outer_tag)], [(3, inner_bore_tag)]
        )

        outer_tag = gmsh.model.occ.addCylinder(
            0.0, 0.0, 0.0, 0.0, 0.0, width, outside_radius
        )
        outer_bore_tag = gmsh.model.occ.addCylinder(
            0.0, 0.0, -mesh_size_m, 0.0, 0.0, width + 2.0 * mesh_size_m, outer_inner
        )
        outer_ring, _ = gmsh.model.occ.cut(
            [(3, outer_tag)], [(3, outer_bore_tag)]
        )

        ball_volumes = [
            (3, gmsh.model.occ.addSphere(x, y, z, layout.ball_radius_m))
            for x, y, z in layout.ball_centers_m
        ]
        gmsh.model.occ.synchronize()

        volume_entities = [
            *inner_ring,
            *outer_ring,
            *ball_volumes,
        ]
        volume_count = sum(1 for dimension, _ in volume_entities if dimension == 3)
        gmsh.model.mesh.generate(3)
        gmsh.write(str(target))
    finally:
        if initialized_here:
            gmsh.finalize()

    return MeshGenerationResult(output_path=target, volume_count=volume_count)
