# SPDX-License-Identifier: Apache-2.0
"""Portable JSON and CSV export for simulation assessment results."""

import csv
import json
import os
import tempfile
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from bearing_toolkit.cfd.evidence_integrity import (
    EvidenceFileFingerprint,
    EvidenceFileVerification,
)
from bearing_toolkit.cfd.fluent_evidence import RotatingWallFluentEvidenceManifest
from bearing_toolkit.cfd.fluent_preflight import FluentEnvironmentPreflight
from bearing_toolkit.cfd.torque_workflow import RotatingWallTorqueCsvValidationReport
from bearing_toolkit.simulation.fluent_convergence import FluentSolverConvergenceAssessment
from bearing_toolkit.simulation.laminar_pipe import LaminarPipeCFDResult
from bearing_toolkit.simulation.laminar_pipe_validation import LaminarPipeAcceptanceReport
from bearing_toolkit.simulation.mesh_independence import MeshIndependenceReport
from bearing_toolkit.simulation.mesh_quality import MeshQualityReport
from bearing_toolkit.workflows.bearing_engineering import BearingEngineeringWorkflowReport

_SUPPORTED_REPORTS = (
    EvidenceFileFingerprint,
    EvidenceFileVerification,
    FluentEnvironmentPreflight,
    RotatingWallFluentEvidenceManifest,
    RotatingWallTorqueCsvValidationReport,
    LaminarPipeCFDResult,
    LaminarPipeAcceptanceReport,
    FluentSolverConvergenceAssessment,
    MeshIndependenceReport,
    MeshQualityReport,
    BearingEngineeringWorkflowReport,
)


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    """Flatten nested report data into stable CSV column names."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        flattened: dict[str, Any] = {}
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            flattened.update(_flatten(item, name))
        return flattened
    if isinstance(value, (list, tuple)):
        return {prefix: json.dumps(value, allow_nan=False)}
    return {prefix: value}


def _report_payload(report: Any) -> dict[str, Any]:
    """Build a versioned, JSON-compatible report payload."""
    if not isinstance(report, _SUPPORTED_REPORTS):
        supported = ", ".join(item.__name__ for item in _SUPPORTED_REPORTS)
        raise TypeError(f"report must be one of: {supported}")
    payload = _json_compatible(asdict(report))
    if isinstance(report, EvidenceFileVerification):
        payload["passed"] = report.passed
    if isinstance(report, BearingEngineeringWorkflowReport):
        payload["accepted"] = report.accepted
    return {
        "schema_version": "1.0",
        "report_type": type(report).__name__,
        "data": payload,
    }


def _json_compatible(value: Any) -> Any:
    """Convert filesystem paths and nested containers to JSON-native values."""
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_compatible(item) for item in value]
    return value


def export_simulation_report(report: Any, output_path: str | Path) -> Path:
    """Write a simulation result or assessment as JSON or one-row CSV.

    The destination extension must be .json or .csv. Parent directories are
    created as needed, and the final file is replaced atomically after a
    successful write. CSV nested values (such as residual pairs and messages)
    are encoded as JSON strings in their corresponding cells.
    """
    if not isinstance(output_path, (str, Path)) or not str(output_path).strip():
        raise ValueError("output_path must be a non-empty path")
    payload = _report_payload(report)
    destination = Path(output_path).expanduser()
    suffix = destination.suffix.lower()
    if suffix not in {".json", ".csv"}:
        raise ValueError("output_path must have a .json or .csv extension")
    destination.parent.mkdir(parents=True, exist_ok=True)

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.",
        suffix=f".tmp{suffix}",
        dir=destination.parent,
        text=True,
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
            if suffix == ".json":
                json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
                stream.write("\n")
            else:
                flattened = {
                    "schema_version": payload["schema_version"],
                    "report_type": payload["report_type"],
                    **_flatten(payload["data"], "data"),
                }
                writer = csv.DictWriter(
                    stream,
                    fieldnames=list(flattened),
                    extrasaction="raise",
                )
                writer.writeheader()
                writer.writerow(flattened)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, destination)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return destination
