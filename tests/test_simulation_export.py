import csv
import json

import pytest

from bearing_toolkit.cfd import (
    RotatingWallFluentEvidenceManifest,
    load_rotating_wall_torque_csv,
    validate_rotating_wall_torque_csv,
)
from bearing_toolkit.simulation.export import export_simulation_report
from bearing_toolkit.simulation.laminar_pipe import LaminarPipeCFDResult
from bearing_toolkit.simulation.mesh_independence import (
    MeshStudyPoint,
    assess_mesh_independence,
)
from bearing_toolkit.simulation.mesh_quality import assess_mesh_quality


@pytest.fixture
def pipe_result() -> LaminarPipeCFDResult:
    return LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=120.0,
        outlet_absolute_pressure_pa=20.0,
        cfd_pressure_drop_pa=100.0,
        analytical_pressure_drop_pa=98.0,
        relative_error_percent=2.0408,
        mean_velocity_m_s=0.5,
        reynolds_number=120.0,
        iterations=300,
        residual_iterations=299,
        final_residuals=(("continuity", 1.0e-7), ("x-velocity", 2.0e-7)),
    )


def test_exports_pipe_result_to_json(tmp_path, pipe_result) -> None:
    destination = tmp_path / "reports" / "pipe.json"
    returned = export_simulation_report(pipe_result, destination)
    payload = json.loads(destination.read_text(encoding="utf-8"))

    assert returned == destination
    assert payload["schema_version"] == "1.0"
    assert payload["report_type"] == "LaminarPipeCFDResult"
    assert payload["data"]["cfd_pressure_drop_pa"] == 100.0
    assert payload["data"]["final_residuals"] == [
        ["continuity", 1.0e-7],
        ["x-velocity", 2.0e-7],
    ]


def test_exports_pipe_result_to_csv(tmp_path, pipe_result) -> None:
    destination = tmp_path / "pipe.csv"
    export_simulation_report(pipe_result, destination)

    with destination.open(encoding="utf-8", newline="") as stream:
        row = next(csv.DictReader(stream))

    assert row["report_type"] == "LaminarPipeCFDResult"
    assert float(row["data.cfd_pressure_drop_pa"]) == 100.0
    assert json.loads(row["data.final_residuals"]) == [
        ["continuity", 1.0e-7],
        ["x-velocity", 2.0e-7],
    ]


@pytest.mark.parametrize("suffix", [".txt", "", ".xlsx"])
def test_rejects_unsupported_extension(tmp_path, pipe_result, suffix) -> None:
    with pytest.raises(ValueError, match="extension"):
        export_simulation_report(pipe_result, tmp_path / f"report{suffix}")


def test_rejects_unsupported_report_type(tmp_path) -> None:
    with pytest.raises(TypeError, match="report must be one of"):
        export_simulation_report({"pressure": 10.0}, tmp_path / "report.json")


def test_rejects_empty_output_path(pipe_result) -> None:
    with pytest.raises(ValueError, match="non-empty"):
        export_simulation_report(pipe_result, " ")


def test_replaces_existing_report_atomically(tmp_path, pipe_result) -> None:
    destination = tmp_path / "pipe.json"
    destination.write_text("old content", encoding="utf-8")

    export_simulation_report(pipe_result, destination)

    assert json.loads(destination.read_text(encoding="utf-8"))["data"][
        "cfd_pressure_drop_pa"
    ] == 100.0


def test_exports_rotating_wall_torque_validation_to_json(tmp_path) -> None:
    monitor = tmp_path / "rotor.csv"
    monitor.write_text(
        "iteration,torque_nm\n1,-0.100\n2,-0.101\n3,-0.1005\n",
        encoding="utf-8",
    )
    history = load_rotating_wall_torque_csv(monitor)
    report = validate_rotating_wall_torque_csv(history, 0.1005, window_size=3)
    destination = tmp_path / "torque-validation.json"
    export_simulation_report(report, destination)
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["report_type"] == "RotatingWallTorqueCsvValidationReport"
    assert payload["data"]["passed"] is True
    assert payload["data"]["history_assessment"]["sample_count"] == 3


def test_exports_rotating_wall_torque_validation_to_csv(tmp_path) -> None:
    monitor = tmp_path / "rotor.csv"
    monitor.write_text(
        "iteration,torque_nm\n1,-0.100\n2,-0.101\n3,-0.1005\n",
        encoding="utf-8",
    )
    history = load_rotating_wall_torque_csv(monitor)
    report = validate_rotating_wall_torque_csv(history, 0.1005, window_size=3)
    destination = tmp_path / "torque-validation.csv"
    export_simulation_report(report, destination)
    with destination.open(encoding="utf-8", newline="") as stream:
        row = next(csv.DictReader(stream))
    assert row["report_type"] == "RotatingWallTorqueCsvValidationReport"
    assert row["data.passed"] == "True"
    assert json.loads(row["data.history_assessment.mean_torque_nm"]) == pytest.approx(0.1005)



def test_exports_fluent_evidence_manifest_to_json(tmp_path) -> None:
    manifest = RotatingWallFluentEvidenceManifest(
        fluent_version="2026 R1",
        pyfluent_version="0.45.1",
        case_file="case/rotor.cas.h5",
        mesh_file="mesh/rotor.msh.h5",
        rotor_wall_zone="rotor-wall",
        housing_wall_zone="housing-wall",
        torque_monitor_csv="reports/torque.csv",
        angular_velocity_rad_s=120.0,
        rotation_axis_origin_m=(0.0, 0.0, 0.0),
        rotation_axis_direction=(0.0, 0.0, 1.0),
        analytical_torque_nm=0.12,
    )
    destination = tmp_path / "fluent-evidence.json"

    export_simulation_report(manifest, destination)
    payload = json.loads(destination.read_text(encoding="utf-8"))

    assert payload["report_type"] == "RotatingWallFluentEvidenceManifest"
    assert payload["data"]["live_solver_run_completed"] is False
    assert payload["data"]["fluent_version"] == "2026 R1"


def test_exports_mesh_quality_and_gci_reports(tmp_path) -> None:
    quality = assess_mesh_quality(
        skewness=(0.1, 0.4, 0.7),
        orthogonal_quality=(0.9, 0.7, 0.5),
        aspect_ratio=(1.0, 2.0, 6.0),
    )
    quality_path = tmp_path / "mesh-quality.csv"
    export_simulation_report(quality, quality_path)
    with quality_path.open(encoding="utf-8", newline="") as stream:
        quality_row = next(csv.DictReader(stream))
    assert quality_row["report_type"] == "MeshQualityReport"
    assert quality_row["data.cell_count"] == "3"
    assert quality_row["data.skewness.maximum"] == "0.7"

    gci = assess_mesh_independence(
        (
            MeshStudyPoint("coarse", 1000, 110.0),
            MeshStudyPoint("medium", 8000, 102.5),
            MeshStudyPoint("fine", 64000, 100.625),
        )
    )
    gci_path = tmp_path / "gci.json"
    export_simulation_report(gci, gci_path)
    gci_payload = json.loads(gci_path.read_text(encoding="utf-8"))
    assert gci_payload["report_type"] == "MeshIndependenceReport"
    assert gci_payload["data"]["fine_grid_gci_percent"] > 0.0
