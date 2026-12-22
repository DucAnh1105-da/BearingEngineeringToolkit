import csv
import json

import pytest

from bearing_toolkit.simulation.export import export_simulation_report
from bearing_toolkit.simulation.laminar_pipe import LaminarPipeCFDResult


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
