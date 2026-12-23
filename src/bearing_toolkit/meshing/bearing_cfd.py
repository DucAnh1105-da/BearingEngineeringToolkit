# SPDX-License-Identifier: Apache-2.0
"""Validated, solver-independent mesh preparation plans for bearing CFD layouts."""

import os
from contextlib import suppress
from dataclasses import dataclass
from math import hypot, isfinite
from pathlib import Path
from typing import Any
from uuid import uuid4

from bearing_toolkit.geometry.bearing_cfd import BearingCfdLayout

DEFAULT_BOOLEAN_OVERLAP_FRACTION = 0.01


@dataclass(frozen=True, slots=True)
class BearingCfdMeshPlan:
    """Solver-independent named-zone and mesh-sizing preparation inputs."""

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
    boolean_overlap_fraction: float = DEFAULT_BOOLEAN_OVERLAP_FRACTION
    boolean_overlap_by_element_m: tuple[tuple[str, float], ...] = ()
    fluid_volume_m3: float = 0.0


def _surface_midpoint(gmsh: Any, surface_tag: int) -> tuple[float, float, float]:
    """Evaluate a surface at the midpoint of its parameter bounds."""
    lower, upper = gmsh.model.getParametrizationBounds(2, surface_tag)
    parameters = [(low + high) / 2.0 for low, high in zip(lower, upper, strict=True)]
    point = gmsh.model.getValue(2, surface_tag, parameters)
    if len(point) != 3 or any(not isfinite(value) for value in point):
        raise RuntimeError(f"Gmsh returned an invalid sample point for surface {surface_tag}")
    return point[0], point[1], point[2]


def _classify_boundary_surfaces(
    gmsh: Any,
    surface_tags: set[int],
    *,
    inner_radius_m: float,
    outer_radius_m: float,
    axial_start_m: float,
    axial_end_m: float,
    tolerance_m: float,
) -> dict[str, list[int]]:
    """Classify OCC boundary faces using evaluated geometry, not padded boxes.

    Gmsh's OCC bounding boxes include a modelling-tolerance expansion. Sampling
    analytic cylinder/plane faces avoids comparing that padding with the physical
    bearing dimensions. A face that cannot be assigned uniquely is rejected.
    """
    surfaces = {
        "inner_ring_wall": [],
        "outer_ring_wall": [],
        "rolling_element_wall": [],
        "inlet": [],
        "outlet": [],
    }
    for surface_tag in sorted(surface_tags):
        surface_type = str(gmsh.model.getType(2, surface_tag)).casefold()
        if "sphere" in surface_type:
            surfaces["rolling_element_wall"].append(surface_tag)
            continue
        if "cylinder" not in surface_type and "plane" not in surface_type:
            raise RuntimeError(
                f"Gmsh produced unsupported oil-domain boundary surface type "
                f"{surface_type!r} for entity {surface_tag}"
            )

        point = _surface_midpoint(gmsh, surface_tag)
        if "cylinder" in surface_type:
            radial_distance_m = hypot(point[0], point[1])
            matches = [
                role
                for role, radius in (
                    ("inner_ring_wall", inner_radius_m),
                    ("outer_ring_wall", outer_radius_m),
                )
                if abs(radial_distance_m - radius) <= tolerance_m
            ]
            if len(matches) != 1:
                raise RuntimeError(
                    f"Gmsh cylinder surface {surface_tag} has sampled radius "
                    f"{radial_distance_m:.12g} m; expected exactly one of "
                    f"{inner_radius_m:.12g} m or {outer_radius_m:.12g} m "
                    f"within {tolerance_m:.3g} m"
                )
            surfaces[matches[0]].append(surface_tag)
            continue

        if "plane" in surface_type:
            matches = [
                role
                for role, axial_position_m in (
                    ("inlet", axial_start_m),
                    ("outlet", axial_end_m),
                )
                if abs(point[2] - axial_position_m) <= tolerance_m
            ]
            if len(matches) != 1:
                raise RuntimeError(
                    f"Gmsh plane surface {surface_tag} has sampled axial coordinate "
                    f"{point[2]:.12g} m; expected exactly one opening plane within "
                    f"{tolerance_m:.3g} m"
                )
            surfaces[matches[0]].append(surface_tag)
            continue

    if not surfaces["inner_ring_wall"]:
        raise RuntimeError("Gmsh did not identify any inner-ring wall surfaces")
    if not surfaces["outer_ring_wall"]:
        raise RuntimeError("Gmsh did not identify any outer-ring wall surfaces")
    if not surfaces["rolling_element_wall"]:
        raise RuntimeError("Gmsh did not identify any rolling-element wall surfaces")
    return surfaces


def _validate_written_mesh(
    gmsh: Any,
    mesh_path: Path,
    expected_groups: tuple[tuple[str, int], ...],
    expected_cell_count: int,
) -> None:
    """Reopen and validate a mesh before it can replace the requested output."""
    with mesh_path.open("rb") as mesh_file:
        header = mesh_file.read(11)
    if header != b"$MeshFormat":
        raise RuntimeError("Written temporary file is not a Gmsh MSH mesh")
    gmsh.open(str(mesh_path))
    groups = {
        gmsh.model.getPhysicalName(dimension, tag): (dimension, tag)
        for dimension, tag in gmsh.model.getPhysicalGroups()
    }
    expected_names = {name for name, _ in expected_groups}
    if set(groups) != expected_names:
        raise RuntimeError(
            f"Written mesh physical groups {sorted(groups)} do not match "
            f"expected groups {sorted(expected_names)}"
        )

    volume_entities = {
        tag for dimension, tag in gmsh.model.getEntities(3) if dimension == 3
    }
    volume_group_entities: set[int] = set()
    surface_group_entities: set[int] = set()
    volume_element_tags: list[int] = []
    for name, dimension in expected_groups:
        group_dimension, group_tag = groups[name]
        if group_dimension != dimension:
            raise RuntimeError(
                f"Written mesh zone {name!r} has dimension {group_dimension}; "
                f"expected {dimension}"
            )
        entities = set(gmsh.model.getEntitiesForPhysicalGroup(dimension, group_tag))
        if not entities:
            raise RuntimeError(f"Written mesh zone {name!r} has no entities")
        if dimension == 3:
            if not entities <= volume_entities:
                raise RuntimeError(f"Written mesh zone {name!r} references missing volumes")
            volume_group_entities.update(entities)
        elif dimension == 2:
            if surface_group_entities.intersection(entities):
                raise RuntimeError("Written mesh surface physical groups overlap")
            surface_group_entities.update(entities)

        group_element_tags: list[int] = []
        for entity in entities:
            _, element_tag_arrays, _ = gmsh.model.mesh.getElements(dimension, entity)
            group_element_tags.extend(tag for tags in element_tag_arrays for tag in tags)
        if not group_element_tags:
            raise RuntimeError(f"Written mesh zone {name!r} has no mesh elements")
        if dimension == 3:
            volume_element_tags.extend(group_element_tags)

    if not volume_group_entities or volume_group_entities != volume_entities:
        raise RuntimeError("Written mesh volume physical group does not cover all volumes")
    if len(volume_element_tags) != expected_cell_count:
        raise RuntimeError(
            f"Written mesh has {len(volume_element_tags)} volume elements; "
            f"expected {expected_cell_count}"
        )
    boundary = gmsh.model.getBoundary(
        [(3, tag) for tag in volume_entities],
        combined=False,
        oriented=False,
        recursive=False,
    )
    boundary_surfaces = {tag for dimension, tag in boundary if dimension == 2}
    if not surface_group_entities <= boundary_surfaces:
        raise RuntimeError("Written mesh surface groups include non-boundary entities")
    qualities = gmsh.model.mesh.getElementQualities(volume_element_tags, "minSICN")
    if len(qualities) != expected_cell_count or any(
        not isfinite(value) or value <= 0.0 or value > 1.0 for value in qualities
    ):
        raise RuntimeError("Written mesh contains invalid 3D element quality")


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
    boolean_overlap_fraction: float = DEFAULT_BOOLEAN_OVERLAP_FRACTION,
) -> BearingCfdMeshResult:
    """Generate a preliminary single-phase oil-envelope mesh using Gmsh OCC.

    The fluid annulus is cut by spherical rolling-element envelopes. Gmsh is
    imported lazily. Cage layouts are rejected because pocket and strut geometry
    is not represented by the current cage descriptor. To avoid zero-clearance
    tangent Boolean singularities, each subtraction sphere is enlarged by the
    explicit ``boolean_overlap_fraction`` (default 1%). This is a meshing
    regularization, not a physical contact or lubricant-film model. No solver is
    launched.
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
    if (
        isinstance(boolean_overlap_fraction, bool)
        or not isinstance(boolean_overlap_fraction, (int, float))
        or not isfinite(boolean_overlap_fraction)
        or not 0.0 < boolean_overlap_fraction <= 0.05
    ):
        raise ValueError("boolean_overlap_fraction must be finite and in the range (0, 0.05]")
    overlap_by_element = tuple(
        (element, element.radius_m * float(boolean_overlap_fraction))
        for element in layout.rolling_elements
    )
    inflated_elements = [
        (element, element.radius_m + overlap_m)
        for element, overlap_m in overlap_by_element
    ]
    for first_index, (first, first_radius_m) in enumerate(inflated_elements):
        for second, second_radius_m in inflated_elements[first_index + 1 :]:
            center_distance_m = hypot(
                hypot(
                    first.center_m[0] - second.center_m[0],
                    first.center_m[1] - second.center_m[1],
                ),
                first.center_m[2] - second.center_m[2],
            )
            if center_distance_m <= first_radius_m + second_radius_m:
                raise ValueError(
                    "boolean overlap would merge rolling elements "
                    f"{first.name!r} and {second.name!r}; reduce the overlap fraction "
                    "or use a bearing layout with positive element clearance"
                )
    try:
        import gmsh
    except ImportError as exc:
        raise ImportError(
            "Gmsh Python API is required. Install the optional cfd-mesh extra."
        ) from exc

    target = plan.output_path
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary_target = target.with_name(f".{target.stem}.{uuid4().hex}.tmp.msh")
    initialized_here = not gmsh.isInitialized()
    original_model = None
    generated_model = f"bearing_oil_domain_{uuid4().hex}"
    validation_model = f"bearing_mesh_validation_{uuid4().hex}"
    model_names_before: set[str] = set()
    original_options: dict[str, float] = {}
    active_exception: BaseException | None = None
    try:
        if initialized_here:
            gmsh.initialize()
        else:
            model_names_before = set(gmsh.model.list())
            original_model = gmsh.model.getCurrent()
            for option_name in (
                "General.Terminal",
                "Mesh.MeshSizeMin",
                "Mesh.MeshSizeMax",
            ):
                original_options[option_name] = gmsh.option.getNumber(option_name)
        gmsh.model.add(generated_model)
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
        annulus, annulus_map = gmsh.model.occ.cut([(3, outer_tag)], [(3, inner_tag)])
        if not any(dimension == 3 for dimension, _ in annulus):
            raise RuntimeError("Gmsh Boolean cut of ring cylinders produced no annulus volume")
        if len(annulus_map) != 2:
            raise RuntimeError(
                "Gmsh returned an incomplete OCC map for the annulus Boolean operation"
            )
        annulus_volume_tags = {
            tag for dimension, tag in annulus if dimension == 3
        }
        mapped_annulus_volume_tags = {
            tag for dimension, tag in annulus_map[0] if dimension == 3
        }
        if mapped_annulus_volume_tags != annulus_volume_tags:
            raise RuntimeError(
                "Gmsh OCC map does not match the annulus volume output"
            )
        rolling_spheres = [
            (
                3,
                gmsh.model.occ.addSphere(
                    *element.center_m,
                    element.radius_m + overlap_by_element[index][1],
                ),
            )
            for index, element in enumerate(layout.rolling_elements)
        ]
        fluid_volumes, boolean_map = gmsh.model.occ.cut(annulus, rolling_spheres)
        if not fluid_volumes:
            raise RuntimeError("Gmsh Boolean cut by rolling elements produced no oil-domain volume")
        if len(boolean_map) != len(annulus) + len(rolling_spheres):
            raise RuntimeError(
                "Gmsh returned an incomplete OCC map for the rolling-element Boolean operation"
            )
        gmsh.model.occ.synchronize()
        volume_tags = [tag for dimension, tag in fluid_volumes if dimension == 3]
        if not volume_tags:
            raise RuntimeError("Gmsh Boolean operations produced no oil-domain volume")
        if len(volume_tags) != len(set(volume_tags)):
            raise RuntimeError("Gmsh Boolean operations returned duplicate oil-domain volumes")
        mapped_fluid_volume_tags = {
            tag
            for object_map in boolean_map[: len(annulus)]
            for dimension, tag in object_map
            if dimension == 3
        }
        if mapped_fluid_volume_tags != set(volume_tags):
            raise RuntimeError(
                "Gmsh OCC object map does not match the oil-domain volume output"
            )
        fluid_volume_m3 = sum(gmsh.model.occ.getMass(3, tag) for tag in volume_tags)
        if not isfinite(fluid_volume_m3) or fluid_volume_m3 <= 0.0:
            raise RuntimeError("Gmsh Boolean operations produced an invalid oil-domain volume")

        boundary = gmsh.model.getBoundary(
            [(3, tag) for tag in volume_tags],
            combined=False,
            oriented=False,
            recursive=False,
        )
        surface_tags = {tag for dimension, tag in boundary if dimension == 2}
        geometry_tolerance_m = max(
            1.0e-12,
            1.0e-8
            * max(
                domain.outer_radius_m,
                domain.axial_end_m - domain.axial_start_m,
            ),
        )
        classified_surfaces = _classify_boundary_surfaces(
            gmsh,
            surface_tags,
            inner_radius_m=domain.inner_radius_m,
            outer_radius_m=domain.outer_radius_m,
            axial_start_m=domain.axial_start_m,
            axial_end_m=domain.axial_end_m,
            tolerance_m=geometry_tolerance_m,
        )

        role_entities: dict[str, tuple[int, list[int]]] = {
            "fluid_volume": (3, volume_tags),
            "inner_ring_wall": (2, classified_surfaces["inner_ring_wall"]),
            "outer_ring_wall": (2, classified_surfaces["outer_ring_wall"]),
            "rolling_element_wall": (2, classified_surfaces["rolling_element_wall"]),
        }
        inlet_zones = layout.boundary_zones.by_role("inlet")
        outlet_zones = layout.boundary_zones.by_role("outlet")
        if len(inlet_zones) > 1 or len(outlet_zones) > 1:
            raise ValueError(
                "mesh preparation supports at most one inlet and one outlet zone"
            )
        if inlet_zones:
            role_entities["inlet"] = (2, classified_surfaces["inlet"])
        if outlet_zones:
            role_entities["outlet"] = (2, classified_surfaces["outlet"])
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
        occupied_entities: dict[int, set[int]] = {}
        for name, dimension, entities in physical_groups:
            if len(entities) != len(set(entities)):
                raise RuntimeError(f"Gmsh zone {name!r} contains duplicate surface entities")
            overlap = occupied_entities.setdefault(dimension, set()).intersection(entities)
            if overlap:
                raise RuntimeError(
                    f"Gmsh physical zone {name!r} overlaps another zone at dimension "
                    f"{dimension}: {sorted(overlap)}"
                )
            occupied_entities[dimension].update(entities)
            physical_tag = gmsh.model.addPhysicalGroup(dimension, entities)
            gmsh.model.setPhysicalName(dimension, physical_tag, name)
            actual_entities = set(gmsh.model.getEntitiesForPhysicalGroup(dimension, physical_tag))
            if actual_entities != set(entities):
                raise RuntimeError(
                    f"Gmsh physical zone {name!r} membership differs from its classified entities"
                )

        rolling_surfaces = classified_surfaces["rolling_element_wall"]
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
        gmsh.write(str(temporary_target))
        element_tags = gmsh.model.mesh.getElements(3)[1]
        cell_count = sum(len(tags) for tags in element_tags)
        if cell_count < 1:
            raise RuntimeError("Gmsh generated no three-dimensional cells")
        if not temporary_target.is_file() or temporary_target.stat().st_size == 0:
            raise RuntimeError("Gmsh did not write a non-empty temporary mesh file")
        qualities = gmsh.model.mesh.getElementQualities(
            [tag for tags in element_tags for tag in tags], "minSICN"
        )
        if len(qualities) == 0 or any(
            not isfinite(value) or value <= 0.0 for value in qualities
        ):
            raise RuntimeError("Gmsh generated non-positive or non-finite 3D element quality")
        expected_groups = tuple((name, dimension) for name, dimension, _ in physical_groups)
        gmsh.model.add(validation_model)
        try:
            _validate_written_mesh(gmsh, temporary_target, expected_groups, cell_count)
        finally:
            if validation_model in gmsh.model.list():
                gmsh.model.setCurrent(validation_model)
                gmsh.model.remove()
        os.replace(temporary_target, target)
    except BaseException as exc:
        active_exception = exc
        raise
    finally:
        if gmsh.isInitialized():
            if initialized_here:
                with suppress(Exception):
                    gmsh.clear()
                if active_exception is None:
                    gmsh.finalize()
                else:
                    with suppress(Exception):
                        gmsh.finalize()
            else:
                for model_name in set(gmsh.model.list()) - model_names_before:
                    with suppress(Exception):
                        gmsh.model.setCurrent(model_name)
                        gmsh.model.remove()
                if original_model and original_model in gmsh.model.list():
                    with suppress(Exception):
                        gmsh.model.setCurrent(original_model)
                for option_name, option_value in original_options.items():
                    with suppress(Exception):
                        gmsh.option.setNumber(option_name, option_value)
        with suppress(OSError):
            temporary_target.unlink(missing_ok=True)

    return BearingCfdMeshResult(
        output_path=target,
        cell_count=cell_count,
        physical_zone_names=plan.physical_zone_names,
        boolean_overlap_fraction=float(boolean_overlap_fraction),
        boolean_overlap_by_element_m=tuple(
            (element.name, overlap_m) for element, overlap_m in overlap_by_element
        ),
        fluid_volume_m3=fluid_volume_m3,
    )
