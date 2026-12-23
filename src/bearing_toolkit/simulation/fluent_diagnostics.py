# SPDX-License-Identifier: Apache-2.0
"""Preflight diagnostics for a live Ansys Fluent solver session."""

from dataclasses import asdict, dataclass
from typing import Any

from bearing_toolkit.simulation.mesh_diagnostics import (
    FluentMeshReport,
    inspect_fluent_mesh,
)


@dataclass(frozen=True, slots=True)
class FluentDiagnosticCheck:
    """One independently evaluated Fluent environment check."""

    name: str
    status: str
    details: str


@dataclass(frozen=True, slots=True)
class FluentEnvironmentReport:
    """Structured readiness report for a live Fluent solver session."""

    product_version: str
    checks: tuple[FluentDiagnosticCheck, ...]
    mesh_report: FluentMeshReport | None = None

    @property
    def ready(self) -> bool:
        """Return true when no requested preflight check failed."""
        return all(check.status != "failed" for check in self.checks)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation of the diagnostics."""
        return asdict(self) | {"ready": self.ready}


def _collection_names(collection: Any) -> set[str]:
    """Read names from a mapping or a PyFluent named-object collection."""
    if isinstance(collection, dict):
        return {str(name) for name in collection}
    getter = getattr(collection, "get_object_names", None)
    if callable(getter):
        return {str(name) for name in getter()}
    child_names = getattr(collection, "child_names", None)
    if child_names is not None:
        return {str(name) for name in child_names}
    raise TypeError("collection does not expose named objects")


def _check_names(
    checks: list[FluentDiagnosticCheck],
    *,
    check_name: str,
    available: set[str],
    required: tuple[str, ...],
) -> None:
    """Append a named-object availability check."""
    missing = tuple(name for name in required if name not in available)
    if missing:
        checks.append(
            FluentDiagnosticCheck(
                check_name,
                "failed",
                "Missing: " + ", ".join(missing) + ". Available: "
                + (", ".join(sorted(available)) or "(none)"),
            )
        )
    else:
        checks.append(
            FluentDiagnosticCheck(
                check_name,
                "passed",
                "Available: " + ", ".join(required),
            )
        )


def inspect_fluent_environment(
    session: Any,
    *,
    required_cell_zones: tuple[str, ...] = ("fluid",),
    required_face_zones: tuple[str, ...] = ("inlet", "outlet", "wall"),
    required_report_definitions: tuple[str, ...] = (
        "pressure-inlet",
        "pressure-outlet",
        "mass-flow-inlet",
        "mass-flow-outlet",
    ),
    required_monitor_sets: tuple[str, ...] = (
        "residual",
        "pressure-inlet-rplot",
        "pressure-outlet-rplot",
        "mass-flow-inlet-rplot",
        "mass-flow-outlet-rplot",
    ),
) -> FluentEnvironmentReport:
    """Inspect version, server health, mesh zones, reports, and monitors.

    A report is diagnostic rather than corrective: this function does not
    create report definitions, modify boundary conditions, initialize, or
    iterate the solver. A failed check is recorded while remaining checks
    continue whenever the session still exposes the relevant API.
    """
    checks: list[FluentDiagnosticCheck] = []
    client = session.client

    try:
        version = str(session.product_version)
        if not version or version.casefold() == "unknown":
            raise RuntimeError("Fluent did not return a product version")
        checks.append(
            FluentDiagnosticCheck("product_version", "passed", version)
        )
    except Exception as exc:
        version = "unknown"
        checks.append(
            FluentDiagnosticCheck("product_version", "failed", str(exc))
        )

    try:
        healthy = bool(session.is_server_healthy())
        checks.append(
            FluentDiagnosticCheck(
                "grpc_server",
                "passed" if healthy else "failed",
                "Fluent gRPC server is healthy"
                if healthy
                else "Fluent gRPC server reported an unhealthy state",
            )
        )
    except Exception as exc:
        checks.append(FluentDiagnosticCheck("grpc_server", "failed", str(exc)))

    mesh_report: FluentMeshReport | None = None
    try:
        mesh_report = inspect_fluent_mesh(session)
        cell_names = {zone.name for zone in mesh_report.cell_zones}
        face_names = {zone.name for zone in mesh_report.face_zones}
        _check_names(
            checks,
            check_name="cell_zones",
            available=cell_names,
            required=required_cell_zones,
        )
        _check_names(
            checks,
            check_name="face_zones",
            available=face_names,
            required=required_face_zones,
        )
        empty_zones = [
            zone.name
            for zone in (*mesh_report.cell_zones, *mesh_report.face_zones)
            if zone.name in (*required_cell_zones, *required_face_zones)
            and zone.entity_count == 0
        ]
        checks.append(
            FluentDiagnosticCheck(
                "zone_entity_counts",
                "failed" if empty_zones else "passed",
                "Empty required zones: " + ", ".join(empty_zones)
                if empty_zones
                else "All required zones contain entities",
            )
        )
    except Exception as exc:
        checks.append(FluentDiagnosticCheck("mesh_inventory", "failed", str(exc)))

    try:
        surface_definitions = client.settings.solution.report_definitions.surface
        available_definitions = _collection_names(surface_definitions)
        _check_names(
            checks,
            check_name="report_definitions",
            available=available_definitions,
            required=required_report_definitions,
        )
    except Exception as exc:
        checks.append(
            FluentDiagnosticCheck("report_definitions", "failed", str(exc))
        )

    try:
        manager = getattr(client, "monitors", None)
        if manager is None:
            manager = getattr(client, "monitors_manager", None)
        if manager is None:
            raise RuntimeError("Fluent monitor manager is unavailable")
        available_monitors = {
            str(name) for name in manager.get_monitor_set_names()
        }
        _check_names(
            checks,
            check_name="monitor_sets",
            available=available_monitors,
            required=required_monitor_sets,
        )
    except Exception as exc:
        checks.append(FluentDiagnosticCheck("monitor_sets", "failed", str(exc)))

    return FluentEnvironmentReport(
        product_version=version,
        checks=tuple(checks),
        mesh_report=mesh_report,
    )
