"""Validated, solver-independent mesh preparation plans for bearing CFD layouts."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from bearing_toolkit.geometry.bearing_cfd import BearingCfdLayout


@dataclass(frozen=True, slots=True)
class BearingCfdMeshPlan:
    """Named-zone and sizing inputs prepared for a future bearing mesher."""

    layout: BearingCfdLayout
    output_path: Path
    mesh_size_by_zone_m: tuple[tuple[str, float], ...]
    physical_zone_names: tuple[str, ...]
    generated: bool = False


@dataclass(frozen=True, slots=True)
class BearingCfdMeshResult:
    """Generated single-phase oil-envelope mesh and named physical zones."""

    output_path: Path
    cell_count: int
    physical_zone_names: tuple[str, ...]
    generated: bool = True


def prepare_bearing_cfd_mesh(
    layout: BearingCfdLayout,
    output_path: str | Path,
    *,
    global_mesh_size_m: float,
    rolling_element_refinement_factor: float = 0.5,
    cage_refinement_factor: float = 0.5,
) -> BearingCfdMeshPlan:
    """Validate mesh sizing and return a named-zone preparation plan.

    This function prepares sizing and boundary-name inputs only; it does not
    construct CAD solids, generate an unstructured mesh, or launch a solver.
    Refinement factors are multiplied by ``global_mesh_size_m``.
    """
    if not isinstance(layout, BearingCfdLayout):
        raise TypeError("layout must be a BearingCfdLayout instance")
    if not isinstance(output_path, (str, Path)) or not str(output_path).strip():
        raise ValueError("output_path must be a non-empty path")
    target = Path(output_path).expanduser()
    if target.suffix.lower() != ".msh":
        raise ValueError("output_path must use the .msh extension")
    if (
        isinstance(global_mesh_size_m, bool)
        or not isinstance(global_mesh_size_m, (int, float))
        or not isfinite(global_mesh_size_m)
        or global_mesh_size_m <= 0.0
    ):
        raise ValueError("global_mesh_size_m must be finite and positive")

    factors = {
        "rolling_element_wall": rolling_element_refinement_factor,
        "cage_wall": cage_refinement_factor,
    }
    size_by_role: dict[str, float] = {}
    for role, factor in factors.items():
        if (
            isinstance(factor, bool)
            or not isinstance(factor, (int, float))
            or not isfinite(factor)
            or not 0.0 < factor <= 1.0
        ):
            raise ValueError(f"{role} refinement factor must be in the range (0, 1]")
        if layout.boundary_zones.by_role(role):
            size_by_role[role] = float(global_mesh_size_m) * float(factor)

    zone_sizes = tuple(
        (zone.name, size_by_role.get(zone.role, float(global_mesh_size_m)))
        for zone in layout.boundary_zones.zones
    )
    return BearingCfdMeshPlan(
        layout=layout,
        output_path=target,
        mesh_size_by_zone_m=zone_sizes,
        physical_zone_names=tuple(zone.name for zone in layout.boundary_zones.zones),
    )


def generate_bearing_cfd_mesh(
    layout: BearingCfdLayout,
    output_path: str | Path,
    *,
    global_mesh_size_m: float,
    rolling_element_refinement_factor: float = 0.5,
) -> BearingCfdMeshResult:
    """Generate a preliminary single-phase oil-envelope mesh using Gmsh OCC.

    The fluid annulus is cut by spherical rolling-element envelopes. Gmsh is
    imported lazily. Cage layouts are rejected because pocket and strut geometry
    is not represented by the current cage descriptor. No solver is launched.
    """
    plan = prepare_bearing_cfd_mesh(
        layout,
        output_path,
        global_mesh_size_m=global_mesh_size_m,
        rolling_element_refinement_factor=rolling_element_refinement_factor,
    )
    if layout.cage is not None:
        raise ValueError(
            "mesh generation with a cage is unsupported until cage pockets and struts are modeled"
        )
    try:
        import gmsh
    except ImportError as exc:
        raise ImportError(
            "Gmsh Python API is required. Install the optional cfd-mesh extra."
        ) from exc

    target = plan.output_path
    target.parent.mkdir(parents=True, exist_ok=True)
    initialized_here = not gmsh.isInitialized()
    if initialized_here:
        gmsh.initialize()
    try:
        gmsh.model.add("bearing_oil_domain")
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber(
            "Mesh.MeshSizeMin", global_mesh_size_m * rolling_element_refinement_factor
        )
        gmsh.option.setNumber("Mesh.MeshSizeMax", global_mesh_size_m)
        domain = layout.lubricant_domain
        width = domain.axial_end_m - domain.axial_start_m
        outer_tag = gmsh.model.occ.addCylinder(
            0.0,
            0.0,
            domain.axial_start_m,
            0.0,
            0.0,
            width,
            domain.outer_radius_m,
        )
        inner_tag = gmsh.model.occ.addCylinder(
            0.0,
            0.0,
            domain.axial_start_m,
            0.0,
            0.0,
            width,
            domain.inner_radius_m,
        )
        annulus, _ = gmsh.model.occ.cut([(3, outer_tag)], [(3, inner_tag)])
        rolling_spheres = [
            (
                3,
                gmsh.model.occ.addSphere(
                    *element.center_m,
                    element.radius_m,
                ),
            )
            for element in layout.rolling_elements
        ]
        fluid_volumes, _ = gmsh.model.occ.cut(annulus, rolling_spheres)
        gmsh.model.occ.synchronize()
        volume_tags = [tag for dimension, tag in fluid_volumes if dimension == 3]
        if not volume_tags:
            raise RuntimeError("Gmsh Boolean operations produced no oil-domain volume")

        boundary = gmsh.model.getBoundary(
            [(3, tag) for tag in volume_tags],
            combined=False,
            oriented=False,
            recursive=False,
        )
        surface_tags = {tag for dimension, tag in boundary if dimension == 2}
        radial_tolerance = 1.0e-6 * max(
            domain.outer_radius_m,
            domain.axial_end_m - domain.axial_start_m,
        )
        inner_surfaces: list[int] = []
        outer_surfaces: list[int] = []
        rolling_surfaces: list[int] = []
        start_opening_surfaces: list[int] = []
        end_opening_surfaces: list[int] = []
        for surface_tag in surface_tags:
            surface_type = str(gmsh.model.getType(2, surface_tag)).casefold()
            if "sphere" in surface_type:
                rolling_surfaces.append(surface_tag)
            elif "cylinder" in surface_type:
                bounds = gmsh.model.getBoundingBox(2, surface_tag)
                radial_extent = max(
                    abs(bounds[0]), abs(bounds[1]), abs(bounds[3]), abs(bounds[4])
                )
                if abs(radial_extent - domain.inner_radius_m) <= radial_tolerance:
                    inner_surfaces.append(surface_tag)
                elif abs(radial_extent - domain.outer_radius_m) <= radial_tolerance:
                    outer_surfaces.append(surface_tag)
            elif "plane" in surface_type:
                bounds = gmsh.model.getBoundingBox(2, surface_tag)
                if abs(bounds[2] - domain.axial_start_m) <= radial_tolerance and abs(
                    bounds[5] - domain.axial_start_m
                ) <= radial_tolerance:
                    start_opening_surfaces.append(surface_tag)
                elif abs(bounds[2] - domain.axial_end_m) <= radial_tolerance and abs(
                    bounds[5] - domain.axial_end_m
                ) <= radial_tolerance:
                    end_opening_surfaces.append(surface_tag)
        if not inner_surfaces or not outer_surfaces or not rolling_surfaces:
            raise RuntimeError(
                "Gmsh could not identify all inner-ring, outer-ring, and rolling-element surfaces"
            )

        role_entities: dict[str, tuple[int, list[int]]] = {
            "fluid_volume": (3, volume_tags),
            "inner_ring_wall": (2, inner_surfaces),
            "outer_ring_wall": (2, outer_surfaces),
            "rolling_element_wall": (2, rolling_surfaces),
        }
        inlet_zones = layout.boundary_zones.by_role("inlet")
        outlet_zones = layout.boundary_zones.by_role("outlet")
        if len(inlet_zones) > 1 or len(outlet_zones) > 1:
            raise ValueError(
                "mesh preparation supports at most one inlet and one outlet zone"
            )
        if inlet_zones:
            role_entities["inlet"] = (2, start_opening_surfaces)
        if outlet_zones:
            role_entities["outlet"] = (2, end_opening_surfaces)
        physical_groups: list[tuple[str, int, list[int]]] = []
        for zone in layout.boundary_zones.zones:
            if zone.role not in role_entities:
                raise ValueError(f"mesh generation does not support zone role {zone.role!r}")
            dimension, entities = role_entities[zone.role]
            if not entities:
                raise RuntimeError(
                    f"Gmsh did not identify entities for zone {zone.name!r}"
                )
            physical_groups.append((zone.name, dimension, entities))
        for name, dimension, entities in physical_groups:
            physical_tag = gmsh.model.addPhysicalGroup(dimension, entities)
            gmsh.model.setPhysicalName(dimension, physical_tag, name)

        rolling_points = gmsh.model.getBoundary(
            [(2, tag) for tag in rolling_surfaces],
            combined=False,
            oriented=False,
            recursive=True,
        )
        point_entities = [(dimension, tag) for dimension, tag in rolling_points if dimension == 0]
        if point_entities:
            rolling_size = global_mesh_size_m * rolling_element_refinement_factor
            gmsh.model.mesh.setSize(point_entities, rolling_size)
        gmsh.model.mesh.generate(3)
        gmsh.write(str(target))
        element_tags = gmsh.model.mesh.getElements(3)[1]
        cell_count = sum(len(tags) for tags in element_tags)
        if cell_count < 1:
            raise RuntimeError("Gmsh generated no three-dimensional cells")
    finally:
        if initialized_here:
            gmsh.finalize()

    return BearingCfdMeshResult(
        output_path=target,
        cell_count=cell_count,
        physical_zone_names=plan.physical_zone_names,
    )
