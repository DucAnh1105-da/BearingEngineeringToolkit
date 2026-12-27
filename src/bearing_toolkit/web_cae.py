# SPDX-License-Identifier: Apache-2.0
"""Mesh inspection and CFD pre/post-processing services for the web API.

The module deliberately separates deterministic engineering calculations from
licensed solver execution. It never fabricates CFD solver results.
"""
from __future__ import annotations

import csv
import io
import math
import tempfile
from typing import Any

import numpy as np
from pydantic import BaseModel, Field, model_validator

MAX_MESH_BYTES = 20 * 1024 * 1024
MAX_CFD_CSV_BYTES = 10 * 1024 * 1024
MAX_PREVIEW_POINTS = 2500
MAX_PREVIEW_CELLS = 3500


class RefinementPlanRequest(BaseModel):
    characteristic_length_m: float = Field(gt=0)
    global_size_m: float = Field(gt=0)
    refinement_levels: int = Field(default=3, ge=2, le=5)
    growth_rate: float = Field(default=1.2, gt=1.0, le=2.0)
    target_y_plus: float | None = Field(default=None, gt=0)
    friction_velocity_m_s: float | None = Field(default=None, gt=0)
    kinematic_viscosity_m2_s: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_wall_inputs(self) -> RefinementPlanRequest:
        supplied = (
            self.target_y_plus,
            self.friction_velocity_m_s,
            self.kinematic_viscosity_m2_s,
        )
        if any(value is not None for value in supplied) and not all(
            value is not None for value in supplied
        ):
            raise ValueError(
                "target_y_plus, friction_velocity_m_s and "
                "kinematic_viscosity_m2_s must be supplied together."
            )
        return self


class PipeFlowRequest(BaseModel):
    diameter_m: float = Field(gt=0)
    length_m: float = Field(gt=0)
    volumetric_flow_rate_m3_s: float = Field(gt=0)
    density_kg_m3: float = Field(gt=0)
    dynamic_viscosity_pa_s: float = Field(gt=0)
    laminar_limit: float = Field(default=2300.0, gt=0)


class RotatingGapRequest(BaseModel):
    inner_radius_m: float = Field(gt=0)
    radial_gap_m: float = Field(gt=0)
    length_m: float = Field(gt=0)
    shaft_speed_rpm: float = Field(gt=0)
    density_kg_m3: float = Field(gt=0)
    dynamic_viscosity_pa_s: float = Field(gt=0)


class GridConvergenceRequest(BaseModel):
    coarse_size_m: float = Field(gt=0)
    medium_size_m: float = Field(gt=0)
    fine_size_m: float = Field(gt=0)
    coarse_result: float
    medium_result: float
    fine_result: float
    safety_factor: float = Field(default=1.25, ge=1.0, le=3.0)

    @model_validator(mode="after")
    def validate_refinement_order(self) -> GridConvergenceRequest:
        if not self.coarse_size_m > self.medium_size_m > self.fine_size_m:
            raise ValueError(
                "Grid sizes must be ordered coarse > medium > fine."
            )
        values = (self.coarse_result, self.medium_result, self.fine_result)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Grid results must be finite.")
        return self


class CfdBoundaryZone(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=40)


class CfdCaseRequest(BaseModel):
    case_name: str = Field(default="CFD case", min_length=1, max_length=100)
    solver: str = Field(default="fluent", pattern="^(fluent)$")
    analysis_type: str = Field(pattern="^(steady|transient)$")
    flow_regime: str = Field(pattern="^(laminar|k-epsilon|k-omega-sst)$")
    density_kg_m3: float = Field(gt=0)
    dynamic_viscosity_pa_s: float = Field(gt=0)
    boundary_zones: list[CfdBoundaryZone] = Field(min_length=2, max_length=100)
    rotating_wall_rpm: float | None = Field(default=None, ge=0)
    energy_equation: bool = False

    @model_validator(mode="after")
    def validate_zone_names(self) -> CfdCaseRequest:
        names = [zone.name.casefold() for zone in self.boundary_zones]
        if len(names) != len(set(names)):
            raise ValueError("Boundary zone names must be unique.")
        return self


def _mesh_format(filename: str) -> str:
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    formats = {
        "msh": "gmsh",
        "vtu": "vtu",
        "vtk": "vtk",
        "unv": "unv",
        "inp": "abaqus",
        "mesh": "medit",
    }
    if extension not in formats:
        raise ValueError(
            "Unsupported mesh extension. Supported formats: MSH, VTU, VTK, UNV, INP."
        )
    return formats[extension]


def _tetra_quality(points: np.ndarray, cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    vertices = points[cells[:, :4]]
    edge_pairs = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
    lengths = np.stack(
        [np.linalg.norm(vertices[:, a] - vertices[:, b], axis=1) for a, b in edge_pairs],
        axis=1,
    )
    matrix = np.stack(
        (vertices[:, 1] - vertices[:, 0],
         vertices[:, 2] - vertices[:, 0],
         vertices[:, 3] - vertices[:, 0]),
        axis=1,
    )
    volumes = np.abs(np.linalg.det(matrix)) / 6.0
    edge_squares = np.sum(lengths**2, axis=1)
    quality = np.divide(
        12.0 * np.power(3.0 * volumes, 2.0 / 3.0),
        edge_squares,
        out=np.zeros_like(volumes),
        where=edge_squares > 0,
    )
    aspect = np.divide(
        np.max(lengths, axis=1),
        np.min(lengths, axis=1),
        out=np.full(len(lengths), math.inf),
        where=np.min(lengths, axis=1) > 0,
    )
    return quality, aspect


def _triangle_quality(points: np.ndarray, cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    vertices = points[cells[:, :3]]
    a = np.linalg.norm(vertices[:, 1] - vertices[:, 0], axis=1)
    b = np.linalg.norm(vertices[:, 2] - vertices[:, 1], axis=1)
    c = np.linalg.norm(vertices[:, 0] - vertices[:, 2], axis=1)
    cross = np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2.0
    edge_sum = a**2 + b**2 + c**2
    quality = np.divide(
        4.0 * math.sqrt(3.0) * area,
        edge_sum,
        out=np.zeros_like(area),
        where=edge_sum > 0,
    )
    aspect = np.divide(
        np.maximum.reduce((a, b, c)),
        np.minimum.reduce((a, b, c)),
        out=np.full(len(a), math.inf),
        where=np.minimum.reduce((a, b, c)) > 0,
    )
    return quality, aspect


def inspect_mesh_bytes(filename: str, data: bytes) -> dict[str, Any]:
    """Read a mesh and return bounded geometry preview and element quality metrics."""
    if not data:
        raise ValueError("The uploaded mesh file is empty.")
    if len(data) > MAX_MESH_BYTES:
        raise ValueError("Mesh file exceeds the 20 MiB upload limit.")
    import meshio

    mesh_format = _mesh_format(filename)
    suffix = "." + filename.rsplit(".", 1)[-1].lower()
    with tempfile.TemporaryDirectory() as temporary_directory:
        mesh_path = f"{temporary_directory}/upload{suffix}"
        with open(mesh_path, "wb") as mesh_file:
            mesh_file.write(data)
        try:
            mesh = meshio.read(mesh_path, file_format=mesh_format)
        except Exception as exc:
            raise ValueError(f"Could not parse the uploaded mesh: {exc}") from exc
    points = np.asarray(mesh.points, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] < 3 or not np.all(np.isfinite(points)):
        raise ValueError("Mesh coordinates must be finite 3D points.")
    points3 = points[:, :3]
    if len(points3) == 0:
        raise ValueError("The mesh contains no nodes.")

    cell_counts: dict[str, int] = {}
    quality_values: list[np.ndarray] = []
    aspect_values: list[np.ndarray] = []
    quality_types: list[str] = []
    preview_cells: list[list[int]] = []
    for block in mesh.cells:
        cells = np.asarray(block.data, dtype=np.int64)
        cell_counts[block.type] = cell_counts.get(block.type, 0) + len(cells)
        if block.type in {"tetra", "tetra10"} and len(cells):
            quality, aspect = _tetra_quality(points3, cells)
            quality_values.append(quality)
            aspect_values.append(aspect)
            quality_types.append("tetra")
        elif block.type in {"triangle", "triangle6"} and len(cells):
            quality, aspect = _triangle_quality(points3, cells)
            quality_values.append(quality)
            aspect_values.append(aspect)
            quality_types.append("triangle")
        if len(preview_cells) < MAX_PREVIEW_CELLS:
            preview_cells.extend(
                {
                    "type": block.type,
                    "nodes": row[:8].tolist(),
                }
                for row in cells[: MAX_PREVIEW_CELLS - len(preview_cells)]
            )

    if not cell_counts:
        raise ValueError("The uploaded file contains no mesh elements.")
    combined_quality = np.concatenate(quality_values) if quality_values else np.array([])
    combined_aspect = np.concatenate(aspect_values) if aspect_values else np.array([])
    finite_aspect = combined_aspect[np.isfinite(combined_aspect)]
    hist = []
    if combined_quality.size:
        counts, edges = np.histogram(combined_quality, bins=np.linspace(0.0, 1.0, 11))
        hist = [
            {"lower": float(edges[i]), "upper": float(edges[i + 1]), "count": int(counts[i])}
            for i in range(len(counts))
        ]

    field_groups = {
        str(name): {"physical_tag": int(value[0]), "dimension": int(value[1])}
        for name, value in mesh.field_data.items()
    }
    return {
        "filename": filename,
        "format": mesh_format,
        "node_count": int(len(points3)),
        "element_count": int(sum(cell_counts.values())),
        "cell_counts": cell_counts,
        "physical_groups": field_groups,
        "bounds_m_or_model_units": {
            "min": np.min(points3, axis=0).tolist(),
            "max": np.max(points3, axis=0).tolist(),
        },
        "quality": {
            "supported_element_types": sorted(set(quality_types)),
            "element_count": int(combined_quality.size),
            "mean": float(np.mean(combined_quality)) if combined_quality.size else None,
            "minimum": float(np.min(combined_quality)) if combined_quality.size else None,
            "maximum": float(np.max(combined_quality)) if combined_quality.size else None,
            "aspect_ratio_mean": float(np.mean(finite_aspect)) if finite_aspect.size else None,
            "aspect_ratio_max": float(np.max(finite_aspect)) if finite_aspect.size else None,
            "quality_histogram": hist,
            "definition": (
                "Normalized tetra edge/volume quality and triangle area/edge quality; "
                "1 is ideal and 0 is degenerate. Not a universal solver quality metric."
            ),
        },
        "preview": {
            "points": points3[:MAX_PREVIEW_POINTS].tolist(),
            "cells": preview_cells,
            "truncated": len(points3) > MAX_PREVIEW_POINTS
            or sum(cell_counts.values()) > MAX_PREVIEW_CELLS,
        },
        "limitations": [
            "Preview is bounded and may omit nodes/elements from large meshes.",
            "Quality metrics are calculated for tetra/tetra10 and triangle/triangle6 only.",
            "Hexahedral, prism, pyramid and high-order Jacobian metrics are not calculated.",
            "Coordinates retain the source file units; no unit conversion is inferred.",
            "This inspection does not prove suitability for Fluent or Mechanical.",
        ],
    }


def build_refinement_plan(payload: RefinementPlanRequest) -> dict[str, Any]:
    """Create an auditable mesh sizing plan; it does not generate a mesh."""
    sizes = [
        payload.global_size_m * 0.5**index
        for index in range(payload.refinement_levels)
    ]
    levels = []
    for index, size in enumerate(sizes):
        ratio = payload.global_size_m / size
        levels.append({
            "level": index + 1,
            "characteristic_size_m": size,
            "relative_size": size / payload.global_size_m,
            "estimated_3d_element_count_factor": ratio**3,
        })
    first_layer = None
    if payload.target_y_plus is not None:
        first_layer = (
            payload.target_y_plus
            * payload.kinematic_viscosity_m2_s
            / payload.friction_velocity_m_s
        )
    return {
        "characteristic_length_m": payload.characteristic_length_m,
        "global_size_m": payload.global_size_m,
        "growth_rate": payload.growth_rate,
        "levels": levels,
        "first_layer_height_m": first_layer,
        "boundary_layer": {
            "target_y_plus": payload.target_y_plus,
            "formula": "y1 = y_plus * nu / u_tau",
            "note": "Requires a justified friction velocity and kinematic viscosity.",
        } if first_layer is not None else None,
        "generated": False,
        "note": "Sizing plan only. Generate and inspect each mesh before using solver results.",
    }


def analyze_laminar_pipe(payload: PipeFlowRequest) -> dict[str, Any]:
    area = math.pi * payload.diameter_m**2 / 4.0
    velocity = payload.volumetric_flow_rate_m3_s / area
    reynolds = (
        payload.density_kg_m3 * velocity * payload.diameter_m
        / payload.dynamic_viscosity_pa_s
    )
    laminar = reynolds < payload.laminar_limit
    pressure_drop = (
        128.0 * payload.dynamic_viscosity_pa_s * payload.length_m
        * payload.volumetric_flow_rate_m3_s / (math.pi * payload.diameter_m**4)
        if laminar else None
    )
    wall_shear = pressure_drop * payload.diameter_m / (4.0 * payload.length_m) if laminar else None
    return {
        "model": "steady fully developed Hagen-Poiseuille pipe flow",
        "mean_velocity_m_s": velocity,
        "reynolds_number": reynolds,
        "regime": "laminar_range" if laminar else "outside_laminar_range",
        "pressure_drop_pa": pressure_drop,
        "wall_shear_stress_pa": wall_shear,
        "mass_flow_rate_kg_s": payload.density_kg_m3 * payload.volumetric_flow_rate_m3_s,
        "assumptions": [
            "Straight circular rigid pipe, incompressible Newtonian fluid.",
            "Steady, fully developed laminar flow with constant properties.",
            "No entrance, exit, bend, elevation or thermal effects.",
        ],
        "warning": None if laminar else (
            "Laminar correlation was not applied because Reynolds number exceeds "
            "the configured screening limit."
        ),
    }


def analyze_rotating_gap(payload: RotatingGapRequest) -> dict[str, Any]:
    omega = 2.0 * math.pi * payload.shaft_speed_rpm / 60.0
    surface_speed = omega * payload.inner_radius_m
    shear_rate = surface_speed / payload.radial_gap_m
    wall_shear = payload.dynamic_viscosity_pa_s * shear_rate
    heat_flux = wall_shear * surface_speed
    area = 2.0 * math.pi * payload.inner_radius_m * payload.length_m
    power = heat_flux * area
    reynolds = (
        payload.density_kg_m3 * surface_speed * payload.radial_gap_m
        / payload.dynamic_viscosity_pa_s
    )
    return {
        "model": "concentric narrow-gap laminar Couette estimate",
        "angular_speed_rad_s": omega,
        "rotor_surface_speed_m_s": surface_speed,
        "shear_rate_s_1": shear_rate,
        "wall_shear_stress_pa": wall_shear,
        "viscous_heat_flux_w_m2": heat_flux,
        "estimated_viscous_power_w": power,
        "gap_reynolds_number": reynolds,
        "assumptions": [
            "Concentric cylinders, uniform radial gap, inner rotor and stationary housing.",
            "Newtonian, incompressible, isothermal lubricant with constant viscosity.",
            "Narrow-gap linear Couette approximation; no pressure-driven or axial flow.",
        ],
        "warning": "Reduced-order estimate; not a CFD solver result.",
    }


def validate_cfd_case(payload: CfdCaseRequest) -> dict[str, Any]:
    roles = [zone.role.lower() for zone in payload.boundary_zones]
    names = [zone.name for zone in payload.boundary_zones]
    checks = [
        {
            "name": "unique_boundary_names",
            "passed": len(names) == len(set(n.casefold() for n in names)),
        },
        {"name": "inlet_zone", "passed": "inlet" in roles},
        {"name": "outlet_zone", "passed": "outlet" in roles},
        {"name": "wall_zone", "passed": "wall" in roles or "rotating_wall" in roles},
        {"name": "rotating_wall_speed", "passed": (
            payload.rotating_wall_rpm is not None
            if "rotating_wall" in roles else True
        )},
    ]
    warnings = []
    if payload.flow_regime != "laminar":
        warnings.append(
            "Turbulence model selection is recorded but model constants, near-wall "
            "treatment and y+ suitability still require engineering review."
        )
    if payload.analysis_type == "transient":
        warnings.append(
            "Transient time-step, Courant number and temporal convergence are not validated."
        )
    if not payload.energy_equation:
        warnings.append(
            "Energy equation is disabled; temperature and heat-transfer outputs are unavailable."
        )
    return {
        "case_name": payload.case_name,
        "solver": payload.solver,
        "analysis_type": payload.analysis_type,
        "flow_regime": payload.flow_regime,
        "fluid": {
            "density_kg_m3": payload.density_kg_m3,
            "dynamic_viscosity_pa_s": payload.dynamic_viscosity_pa_s,
        },
        "boundary_zones": [zone.model_dump() for zone in payload.boundary_zones],
        "checks": checks,
        "ready_for_solver_review": all(item["passed"] for item in checks),
        "warnings": warnings,
        "solver_execution": "not_started",
        "note": (
            "This endpoint validates case metadata only; it does not write "
            "or run a Fluent case."
        ),
    }


def analyze_cfd_field_csv(filename: str, data: bytes) -> dict[str, Any]:
    if len(data) > MAX_CFD_CSV_BYTES:
        raise ValueError("CFD result CSV exceeds the 10 MiB upload limit.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CFD result CSV must be UTF-8 encoded.") from exc
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV requires a header row.")
    required = {"pressure_pa", "velocity_x_m_s", "velocity_y_m_s", "velocity_z_m_s"}
    if not required.issubset(set(reader.fieldnames)):
        raise ValueError(
            "Required columns: pressure_pa, velocity_x_m_s, "
            "velocity_y_m_s, velocity_z_m_s."
        )
    records = []
    for row_number, row in enumerate(reader, start=2):
        try:
            values = {key: float(row[key]) for key in required}
            if not all(math.isfinite(value) for value in values.values()):
                raise ValueError
            velocity = math.sqrt(
                values["velocity_x_m_s"]**2
                + values["velocity_y_m_s"]**2
                + values["velocity_z_m_s"]**2
            )
            record: dict[str, Any] = {**values, "velocity_magnitude_m_s": velocity}
            for coordinate in ("x_m", "y_m", "z_m"):
                if coordinate in row and row[coordinate] not in (None, ""):
                    record[coordinate] = float(row[coordinate])
                    if not math.isfinite(record[coordinate]):
                        raise ValueError
            if "boundary_role" in row and row["boundary_role"]:
                record["boundary_role"] = row["boundary_role"].strip().lower()
            if "temperature_k" in row and row["temperature_k"] not in (None, ""):
                record["temperature_k"] = float(row["temperature_k"])
                if not math.isfinite(record["temperature_k"]):
                    raise ValueError
            records.append(record)
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f"Invalid numeric CFD data on CSV row {row_number}.") from exc
    if not records:
        raise ValueError("CSV contains no result rows.")
    pressure = np.asarray([item["pressure_pa"] for item in records])
    velocity = np.asarray([item["velocity_magnitude_m_s"] for item in records])
    stride = max(1, math.ceil(len(records) / 1500))
    preview = records[::stride][:1500]
    role_pressures: dict[str, list[float]] = {}
    for record in records:
        role = record.get("boundary_role")
        if role in {"inlet", "outlet"}:
            role_pressures.setdefault(role, []).append(record["pressure_pa"])
    pressure_drop = None
    if role_pressures.get("inlet") and role_pressures.get("outlet"):
        pressure_drop = float(
            np.mean(role_pressures["inlet"]) - np.mean(role_pressures["outlet"])
        )
    coordinates_available = all(
        all(coordinate in record for coordinate in ("x_m", "y_m"))
        for record in records
    )
    temperature_values = [
        record["temperature_k"] for record in records if "temperature_k" in record
    ]
    return {
        "filename": filename,
        "row_count": len(records),
        "pressure_pa": {
            "minimum": float(np.min(pressure)),
            "maximum": float(np.max(pressure)),
            "mean": float(np.mean(pressure)),
        },
        "velocity_magnitude_m_s": {
            "minimum": float(np.min(velocity)),
            "maximum": float(np.max(velocity)),
            "mean": float(np.mean(velocity)),
        },
        "pressure_drop_inlet_to_outlet_pa": pressure_drop,
        "temperature_k": {
            "minimum": float(min(temperature_values)),
            "maximum": float(max(temperature_values)),
            "mean": float(np.mean(temperature_values)),
        } if temperature_values else None,
        "spatial_preview_available": coordinates_available,
        "preview": preview,
        "limitations": [
            "CSV statistics describe exported samples/cells and are not volume-weighted.",
            "No spatial interpolation or contour reconstruction is performed.",
            "Spatial preview, when coordinates are provided, is a sample scatter/vector plot only.",
            "Pressure drop is reported only when boundary_role labels include inlet and outlet.",
            (
                "Pressure reference and exported field locations must be "
                "documented by the solver user."
            ),
        ],
    }


def analyze_grid_convergence(payload: GridConvergenceRequest) -> dict[str, Any]:
    """Estimate observed order and fine-grid GCI for three monotonically converged grids."""
    coarse, medium, fine = (
        payload.coarse_result,
        payload.medium_result,
        payload.fine_result,
    )
    delta_coarse_medium = coarse - medium
    delta_medium_fine = medium - fine
    if delta_coarse_medium * delta_medium_fine <= 0:
        return {
            "available": False,
            "convergence_type": "oscillatory_or_non_monotonic",
            "note": (
                "The three results do not show monotonic convergence. "
                "Do not report a standard monotonic Richardson/GCI estimate."
            ),
        }
    if abs(fine) <= 1e-15:
        return {
            "available": False,
            "convergence_type": "zero_fine_result",
            "note": "Relative GCI is undefined when the fine-grid result is zero.",
        }

    ratio_21 = payload.coarse_size_m / payload.medium_size_m
    ratio_32 = payload.medium_size_m / payload.fine_size_m
    observed_ratio = abs(delta_coarse_medium / delta_medium_fine)

    def residual(order: float) -> float:
        numerator = ratio_21**order - 1.0
        denominator = 1.0 - ratio_32**(-order)
        return numerator / denominator - observed_ratio

    lower, upper = 0.01, 10.0
    lower_value, upper_value = residual(lower), residual(upper)
    if lower_value * upper_value > 0:
        return {
            "available": False,
            "convergence_type": "order_not_bracketed",
            "refinement_ratio_21": ratio_21,
            "refinement_ratio_32": ratio_32,
            "note": "Observed order could not be bracketed between 0.01 and 10.",
        }
    for _ in range(100):
        middle_order = 0.5 * (lower + upper)
        middle_value = residual(middle_order)
        if abs(middle_value) < 1e-12:
            lower = upper = middle_order
            break
        if lower_value * middle_value <= 0:
            upper, upper_value = middle_order, middle_value
        else:
            lower, lower_value = middle_order, middle_value
    observed_order = 0.5 * (lower + upper)
    denominator_32 = ratio_32**observed_order - 1.0
    denominator_21 = ratio_21**observed_order - 1.0
    extrapolated_fine = fine + (fine - medium) / denominator_32
    gci_fine = (
        payload.safety_factor
        * abs((fine - medium) / fine)
        / denominator_32
        * 100.0
    )
    gci_medium = (
        payload.safety_factor
        * abs((medium - coarse) / medium)
        / denominator_21
        * 100.0
        if abs(medium) > 1e-15 else None
    )
    asymptotic_ratio = (
        gci_medium / (ratio_21**observed_order * gci_fine)
        if gci_medium is not None and gci_fine > 0 else None
    )
    return {
        "available": True,
        "convergence_type": "monotonic",
        "observed_order": observed_order,
        "refinement_ratio_21": ratio_21,
        "refinement_ratio_32": ratio_32,
        "richardson_extrapolated_fine_result": extrapolated_fine,
        "fine_grid_gci_percent": gci_fine,
        "medium_grid_gci_percent": gci_medium,
        "asymptotic_range_ratio": asymptotic_ratio,
        "safety_factor": payload.safety_factor,
        "note": (
            "Three-grid scalar Richardson/GCI estimate. It does not establish "
            "mesh quality, solver convergence, physical validity or spatial error "
            "for fields not represented by the supplied scalar."
        ),
    }


def solver_capabilities() -> dict[str, Any]:
    try:
        from importlib.util import find_spec

        available = find_spec("ansys.fluent.core") is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        available = False
    return {
        "solver": "Ansys Fluent via PyFluent",
        "python_package_available": available,
        "execution_enabled": False,
        "reason": (
            "The hosted API does not have an Ansys license or a user-controlled "
            "local solver runtime. "
            "Solver execution is intentionally disabled rather than simulated."
        ),
        "next_requirement": (
            "A separately authenticated local agent on the user's Ansys workstation, "
            "with a validated Fluent installation and license."
        ),
    }
