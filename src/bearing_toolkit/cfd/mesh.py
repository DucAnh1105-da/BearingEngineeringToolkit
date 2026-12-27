# SPDX-License-Identifier: Apache-2.0
"""Gmsh mesh generation for a straight circular CFD oil-feed passage."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from bearing_toolkit.cfd.pressure_drop import CircularOilFeedPassage


@dataclass(frozen=True, slots=True)
class CircularPipeMeshConfig:
    """Mesh controls for a first-order tetrahedral circular pipe mesh."""

    passage: CircularOilFeedPassage
    target_size_m: float

    def __post_init__(self) -> None:
        if not isinstance(self.passage, CircularOilFeedPassage):
            raise TypeError("passage must be a CircularOilFeedPassage instance")
        if (
            isinstance(self.target_size_m, bool)
            or not isinstance(self.target_size_m, (int, float))
            or not isfinite(self.target_size_m)
            or self.target_size_m <= 0.0
        ):
            raise ValueError("target_size_m must be a finite positive value")


@dataclass(frozen=True, slots=True)
class CircularPipeMeshResult:
    """Summary of a generated 3D pipe mesh and its named boundaries."""

    output_path: str
    node_count: int
    volume_element_count: int
    inlet_surface_count: int
    outlet_surface_count: int
    wall_surface_count: int


def _generate_circular_pipe_mesh(
    config: CircularPipeMeshConfig,
    output_path: str | Path,
    *,
    expected_suffix: str,
) -> CircularPipeMeshResult:
    """Generate a tetrahedral pipe mesh with named physical groups."""
    if not isinstance(config, CircularPipeMeshConfig):
        raise TypeError("config must be a CircularPipeMeshConfig instance")
    if not isinstance(output_path, (str, Path)) or not str(output_path).strip():
        raise ValueError("output_path must be a non-empty path")
    destination = Path(output_path).expanduser().resolve()
    if destination.suffix.lower() != expected_suffix:
        raise ValueError(f"output_path must use the {expected_suffix} extension")

    try:
        import gmsh
    except ImportError as exc:
        raise ImportError(
            "Gmsh is required for CFD mesh generation. "
            "Install the optional 'cfd-mesh' dependency."
        ) from exc

    owns_session = not gmsh.isInitialized()
    if owns_session:
        # The API may call Gmsh from a worker thread; do not install a main-thread SIGINT handler.
        gmsh.initialize(interruptible=False)

    try:
        gmsh.model.add("circular_oil_feed")
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)

        passage = config.passage
        volume_tag = gmsh.model.occ.addCylinder(
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            passage.length_m,
            passage.diameter_m / 2.0,
        )
        gmsh.model.occ.synchronize()

        boundary = gmsh.model.getBoundary(
            [(3, volume_tag)],
            combined=False,
            oriented=False,
            recursive=False,
        )
        tolerance = max(1.0e-7, passage.length_m * 1.0e-8)
        inlet_surfaces: list[int] = []
        outlet_surfaces: list[int] = []
        wall_surfaces: list[int] = []

        for dimension, surface_tag in boundary:
            if dimension != 2:
                continue
            center_of_mass = gmsh.model.occ.getCenterOfMass(2, surface_tag)
            center_z = center_of_mass[2]
            if abs(center_z) <= tolerance:
                inlet_surfaces.append(surface_tag)
            elif abs(center_z - passage.length_m) <= tolerance:
                outlet_surfaces.append(surface_tag)
            else:
                wall_surfaces.append(surface_tag)

        if not inlet_surfaces or not outlet_surfaces or not wall_surfaces:
            raise RuntimeError(
                "Gmsh could not identify all inlet, outlet, and wall surfaces"
            )

        inlet_group = gmsh.model.addPhysicalGroup(2, inlet_surfaces, 1)
        outlet_group = gmsh.model.addPhysicalGroup(2, outlet_surfaces, 2)
        wall_group = gmsh.model.addPhysicalGroup(2, wall_surfaces, 3)
        fluid_group = gmsh.model.addPhysicalGroup(3, [volume_tag], 4)
        gmsh.model.setPhysicalName(2, inlet_group, "inlet")
        gmsh.model.setPhysicalName(2, outlet_group, "outlet")
        gmsh.model.setPhysicalName(2, wall_group, "wall")
        gmsh.model.setPhysicalName(3, fluid_group, "fluid")

        gmsh.model.mesh.setSize(
            gmsh.model.getEntities(0),
            config.target_size_m,
        )
        gmsh.model.mesh.generate(3)

        destination.parent.mkdir(parents=True, exist_ok=True)
        gmsh.write(str(destination))

        node_tags, _, _ = gmsh.model.mesh.getNodes()
        _, element_tags, _ = gmsh.model.mesh.getElements(3)
        element_count = sum(len(tags) for tags in element_tags)

        return CircularPipeMeshResult(
            output_path=str(destination),
            node_count=len(node_tags),
            volume_element_count=element_count,
            inlet_surface_count=len(inlet_surfaces),
            outlet_surface_count=len(outlet_surfaces),
            wall_surface_count=len(wall_surfaces),
        )
    finally:
        if owns_session:
            gmsh.finalize()


def generate_circular_pipe_mesh(
    config: CircularPipeMeshConfig,
    output_path: str | Path,
) -> CircularPipeMeshResult:
    """Generate a Gmsh-format .msh volume mesh with named physical groups."""
    return _generate_circular_pipe_mesh(
        config,
        output_path,
        expected_suffix=".msh",
    )


def generate_circular_pipe_neutral_mesh(
    config: CircularPipeMeshConfig,
    output_path: str | Path,
) -> CircularPipeMeshResult:
    """Generate a GAMBIT Neutral .neu mesh that Fluent can import.

    Gmsh writes the 3D physical volume group as an element group and the
    physical boundary surfaces as named GAMBIT boundary-condition sets.
    The exported file is not Fluent CFF; Fluent reads it through its
    GAMBIT-neutral mesh import path.
    """
    return _generate_circular_pipe_mesh(
        config,
        output_path,
        expected_suffix=".neu",
    )
