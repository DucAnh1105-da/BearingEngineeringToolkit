from __future__ import annotations

import tempfile
from pathlib import Path

import meshio
import numpy as np
import pytest
from fastapi.testclient import TestClient

from bearing_toolkit.web_api import app
from bearing_toolkit.web_cae import (
    PipeFlowRequest,
    RefinementPlanRequest,
    RotatingGapRequest,
    analyze_laminar_pipe,
    analyze_rotating_gap,
    build_refinement_plan,
    inspect_mesh_bytes,
)

client = TestClient(app)


def _tetra_vtu_bytes() -> bytes:
    mesh = meshio.Mesh(
        points=np.array([
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]),
        cells=[("tetra", np.array([[0, 1, 2, 3]]))],
    )
    with tempfile.TemporaryDirectory() as temporary_directory:
        mesh_path = Path(temporary_directory) / "unit-tetra.vtu"
        meshio.write(mesh_path, mesh, file_format="vtu")
        return mesh_path.read_bytes()


def test_mesh_inspection_reports_tetra_quality_and_preview() -> None:
    result = inspect_mesh_bytes("unit-tetra.vtu", _tetra_vtu_bytes())
    assert result["node_count"] == 4
    assert result["element_count"] == 1
    assert result["cell_counts"]["tetra"] == 1
    assert 0.0 < result["quality"]["minimum"] <= 1.0
    assert len(result["preview"]["points"]) == 4
    assert result["preview"]["truncated"] is False


def test_mesh_inspection_rejects_unknown_format_and_oversize() -> None:
    with pytest.raises(ValueError, match="Unsupported mesh extension"):
        inspect_mesh_bytes("mesh.exe", b"not a mesh")
    with pytest.raises(ValueError, match="20 MiB"):
        inspect_mesh_bytes("mesh.vtu", b"x" * (20 * 1024 * 1024 + 1))


def test_refinement_plan_and_wall_first_layer() -> None:
    result = build_refinement_plan(
        RefinementPlanRequest(
            characteristic_length_m=0.1,
            global_size_m=0.01,
            refinement_levels=3,
            target_y_plus=1.0,
            friction_velocity_m_s=0.1,
            kinematic_viscosity_m2_s=1e-5,
        )
    )
    assert [item["characteristic_size_m"] for item in result["levels"]] == pytest.approx(
        [0.01, 0.005, 0.0025]
    )
    assert result["first_layer_height_m"] == pytest.approx(1e-4)
    assert result["generated"] is False


def test_pipe_and_rotating_gap_analytical_models() -> None:
    pipe = analyze_laminar_pipe(
        PipeFlowRequest(
            diameter_m=0.01,
            length_m=0.5,
            volumetric_flow_rate_m3_s=1e-6,
            density_kg_m3=860,
            dynamic_viscosity_pa_s=0.046,
        )
    )
    assert pipe["regime"] == "laminar_range"
    assert pipe["pressure_drop_pa"] > 0

    gap = analyze_rotating_gap(
        RotatingGapRequest(
            inner_radius_m=0.02,
            radial_gap_m=0.001,
            length_m=0.05,
            shaft_speed_rpm=1800,
            density_kg_m3=860,
            dynamic_viscosity_pa_s=0.046,
        )
    )
    assert gap["estimated_viscous_power_w"] > 0
    assert gap["wall_shear_stress_pa"] > 0


def test_mesh_and_cfd_api_routes() -> None:
    response = client.post(
        "/api/v1/mesh/inspect",
        files={"file": ("unit-tetra.vtu", _tetra_vtu_bytes(), "application/octet-stream")},
    )
    assert response.status_code == 200
    assert response.json()["quality"]["element_count"] == 1

    plan = client.post(
        "/api/v1/mesh/refinement-plan",
        json={"characteristic_length_m": 0.1, "global_size_m": 0.01},
    )
    assert plan.status_code == 200
    assert plan.json()["generated"] is False

    pipe = client.post(
        "/api/v1/cfd/pipe/analyze",
        json={
            "diameter_m": 0.01,
            "length_m": 0.5,
            "volumetric_flow_rate_m3_s": 1e-6,
            "density_kg_m3": 860,
            "dynamic_viscosity_pa_s": 0.046,
        },
    )
    assert pipe.status_code == 200
    assert pipe.json()["pressure_drop_pa"] > 0


def test_cfd_case_validation_requires_core_boundaries() -> None:
    response = client.post(
        "/api/v1/cfd/case/validate",
        json={
            "case_name": "Oil gap",
            "analysis_type": "steady",
            "flow_regime": "laminar",
            "density_kg_m3": 860,
            "dynamic_viscosity_pa_s": 0.046,
            "boundary_zones": [
                {"name": "inlet", "role": "inlet"},
                {"name": "outlet", "role": "outlet"},
                {"name": "rotor", "role": "rotating_wall"},
            ],
            "rotating_wall_rpm": 1800,
        },
    )
    assert response.status_code == 200
    assert response.json()["ready_for_solver_review"] is True
    assert response.json()["solver_execution"] == "not_started"


def test_cfd_csv_postprocessing_and_solver_disclosure() -> None:
    csv_data = (
        "pressure_pa,velocity_x_m_s,velocity_y_m_s,velocity_z_m_s\n"
        "100000,1,0,0\n"
        "99000,0,2,0\n"
    )
    response = client.post(
        "/api/v1/cfd/results/analyze",
        files={"file": ("fields.csv", csv_data, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["row_count"] == 2
    assert response.json()["velocity_magnitude_m_s"]["maximum"] == pytest.approx(2.0)

    capability = client.get("/api/v1/cfd/solver/capabilities")
    assert capability.status_code == 200
    assert capability.json()["execution_enabled"] is False


def test_cfd_field_csv_inlet_outlet_pressure_drop_and_coordinates() -> None:
    from bearing_toolkit.web_cae import analyze_cfd_field_csv

    data = (
        b"x_m,y_m,pressure_pa,velocity_x_m_s,velocity_y_m_s,"
        b"velocity_z_m_s,boundary_role\n"
        b"0,0,120000,1,0,0,inlet\n"
        b"1,0,100000,0,1,0,outlet\n"
    )
    result = analyze_cfd_field_csv("field.csv", data)
    assert result["spatial_preview_available"] is True
    assert result["pressure_drop_inlet_to_outlet_pa"] == pytest.approx(20_000.0)
    assert result["preview"][0]["x_m"] == 0.0


def test_three_grid_gci_for_monotonic_convergence() -> None:
    from bearing_toolkit.web_cae import (
        GridConvergenceRequest,
        analyze_grid_convergence,
    )

    result = analyze_grid_convergence(
        GridConvergenceRequest(
            coarse_size_m=0.004,
            medium_size_m=0.002,
            fine_size_m=0.001,
            coarse_result=105.0,
            medium_result=101.2,
            fine_result=100.3,
        )
    )
    assert result["available"] is True
    assert result["observed_order"] == pytest.approx(2.078, abs=0.01)
    assert result["fine_grid_gci_percent"] > 0
    assert result["richardson_extrapolated_fine_result"] == pytest.approx(100.0, abs=0.1)


def test_three_grid_gci_rejects_non_monotonic_results() -> None:
    from bearing_toolkit.web_cae import (
        GridConvergenceRequest,
        analyze_grid_convergence,
    )

    result = analyze_grid_convergence(
        GridConvergenceRequest(
            coarse_size_m=0.004,
            medium_size_m=0.002,
            fine_size_m=0.001,
            coarse_result=105.0,
            medium_result=99.0,
            fine_result=101.0,
        )
    )
    assert result["available"] is False
    assert result["convergence_type"] == "oscillatory_or_non_monotonic"
