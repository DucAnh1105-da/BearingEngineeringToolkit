# SPDX-License-Identifier: Apache-2.0
"""Mesh-zone inspection and preflight validation for Fluent solver cases."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class FluentZoneSummary:
    """Basic metadata for one cell or face zone in a Fluent mesh."""

    name: str
    zone_id: int
    thread_type: str
    zone_type: str
    entity_count: int


@dataclass(frozen=True, slots=True)
class FluentMeshReport:
    """Zone inventory returned by a live Fluent solver session."""

    cell_zones: tuple[FluentZoneSummary, ...]
    face_zones: tuple[FluentZoneSummary, ...]

    @property
    def zone_names(self) -> tuple[str, ...]:
        """Return all cell and face zone names."""
        return tuple(zone.name for zone in (*self.cell_zones, *self.face_zones))


def inspect_fluent_mesh(session: Any) -> FluentMeshReport:
    """Read cell/face zone names, IDs, types, and entity counts from Fluent."""
    client = session.client
    zones_info = client.fields.solution_variable_info.get_zones_info()
    cell_zones: list[FluentZoneSummary] = []
    face_zones: list[FluentZoneSummary] = []

    for name in zones_info.zone_names:
        zone = zones_info[name]
        thread_type = str(zone.thread_type)
        normalized_type = thread_type.casefold()
        if normalized_type == "cell":
            destination = cell_zones
        elif normalized_type == "face":
            destination = face_zones
        else:
            raise RuntimeError(
                f"Unsupported Fluent thread type {thread_type!r} for zone {name!r}"
            )

        entity_count = int(zone.count)
        if entity_count < 0:
            raise RuntimeError(f"Negative entity count reported for zone {name!r}")
        destination.append(
            FluentZoneSummary(
                name=name,
                zone_id=int(zone.zone_id),
                thread_type=thread_type,
                zone_type=str(zone.zone_type),
                entity_count=entity_count,
            )
        )

    return FluentMeshReport(
        cell_zones=tuple(cell_zones),
        face_zones=tuple(face_zones),
    )


def validate_pipe_mesh_zones(
    report: FluentMeshReport,
    *,
    fluid_zone_name: str,
    inlet_zone_name: str,
    outlet_zone_name: str,
    wall_zone_name: str,
) -> None:
    """Require one named fluid cell zone and three distinct named face zones."""
    if not isinstance(report, FluentMeshReport):
        raise TypeError("report must be a FluentMeshReport instance")

    required_face_names = (inlet_zone_name, outlet_zone_name, wall_zone_name)
    if len(set(required_face_names)) != len(required_face_names):
        raise ValueError("inlet, outlet, and wall zone names must be distinct")

    cell_names = {zone.name for zone in report.cell_zones}
    face_names = {zone.name for zone in report.face_zones}
    missing: list[str] = []
    if fluid_zone_name not in cell_names:
        missing.append(f"fluid cell zone {fluid_zone_name!r}")
    missing.extend(
        f"face zone {name!r}"
        for name in required_face_names
        if name not in face_names
    )
    if missing:
        raise ValueError(
            "Fluent mesh is missing required zones: " + ", ".join(missing)
        )

    required_names = (fluid_zone_name, *required_face_names)
    zone_counts = {
        zone.name: zone.entity_count
        for zone in (*report.cell_zones, *report.face_zones)
    }
    empty_required = [
        name for name in required_names if zone_counts.get(name, 0) == 0
    ]
    if empty_required:
        raise ValueError(
            "Fluent mesh contains empty required zones: "
            + ", ".join(repr(name) for name in empty_required)
        )



@dataclass(frozen=True, slots=True)
class FluentPipeMeshValidationResult:
    """Result of loading and validating a Fluent-native pipe mesh."""

    product_version: str
    mesh_report: FluentMeshReport
    mesh_check_completed: bool


def validate_fluent_pipe_mesh(
    session: Any,
    mesh_path: str | Path,
    *,
    fluid_zone_name: str = "fluid",
    inlet_zone_name: str = "inlet",
    outlet_zone_name: str = "outlet",
    wall_zone_name: str = "wall",
) -> FluentPipeMeshValidationResult:
    """Load a Fluent-native mesh, run Fluent's mesh check, and validate zones."""
    if not isinstance(mesh_path, (str, Path)) or not str(mesh_path).strip():
        raise ValueError("mesh_path must be a non-empty path")
    session.read_fluent_mesh(mesh_path)
    client = session.client
    client.settings.mesh.check()
    report = inspect_fluent_mesh(session)
    validate_pipe_mesh_zones(
        report,
        fluid_zone_name=fluid_zone_name,
        inlet_zone_name=inlet_zone_name,
        outlet_zone_name=outlet_zone_name,
        wall_zone_name=wall_zone_name,
    )
    return FluentPipeMeshValidationResult(
        product_version=str(getattr(session, "product_version", "unknown")),
        mesh_report=report,
        mesh_check_completed=True,
    )
