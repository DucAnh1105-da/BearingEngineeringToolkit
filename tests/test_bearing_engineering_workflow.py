import json

import pytest

from bearing_toolkit.cfd.lubrication import FlowPassage, LubricantProperties
from bearing_toolkit.cfd.rotating_wall import RotatingWallCaseConfig
from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel
from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.simulation.export import export_simulation_report
from bearing_toolkit.workflows import (
    BearingEngineeringWorkflowInput,
    ThermalBoundaryInput,
    run_bearing_engineering_workflow,
)


@pytest.fixture
def inputs(tmp_path) -> BearingEngineeringWorkflowInput:
    oil = LubricantProperties("Test oil", 860.0, 0.046, 1900.0, 0.13)
    viscosity = LubricantTemperatureModel(
        base_properties=oil,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=100.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=10.0,
    )
    bearing = BearingGeometry(
        "TEST-6207",
        "deep_groove_ball",
        0.035,
        0.072,
        0.017,
        0.0535,
        0.011,
        9,
    )
    return BearingEngineeringWorkflowInput(
        bearing=bearing,
        radial_load_n=1200.0,
        shaft_speed_rpm=1800.0,
        dynamic_load_rating_n=25000.0,
        life_bearing_type="ball",
        lubricant_model=viscosity,
        operating_temperature_c=70.0,
        flow_passage=FlowPassage(1.0e-4, 0.04),
        volumetric_flow_rate_m3_s=1.0e-5,
        mesh_output_path=tmp_path / "bearing.msh",
        global_mesh_size_m=0.001,
    )


def test_runs_integrated_analytical_workflow_without_solver(inputs) -> None:
    report = run_bearing_engineering_workflow(inputs)

    assert report.accepted
    assert report.bearing_designation == "TEST-6207"
    assert report.lubricant_state.temperature_c == pytest.approx(70.0)
    assert report.radial_load_distribution.reconstructed_radial_load_n == pytest.approx(
        1200.0
    )
    assert report.basic_rating_life.life_hours > 0.0
    assert report.internal_flow.mass_flow_rate_kg_s > 0.0
    assert report.bearing_frequencies is not None
    assert report.cfd_mesh_plan.generated is False
    assert report.live_cfd_run_completed is False
    assert not any("solver" in check.name for check in report.validation_checks)


def test_supports_optional_thermal_and_couette_estimates(inputs) -> None:
    torque_case = RotatingWallCaseConfig(
        lubricant_model=inputs.lubricant_model,
        lubricant_temperature_k=343.15,
        inner_radius_m=0.015,
        radial_gap_m=0.001,
        axial_length_m=0.017,
        angular_velocity_rad_s=100.0,
    )
    updated = BearingEngineeringWorkflowInput(
        **{
            **{name: getattr(inputs, name) for name in inputs.__dataclass_fields__},
            "thermal_boundary": ThermalBoundaryInput(45.0, 500.0, 100.0, 293.15),
            "rotating_wall_case": torque_case,
        }
    )

    report = run_bearing_engineering_workflow(updated)

    assert report.thermal_estimate is not None
    assert report.rotating_wall_estimate is not None
    assert report.rotating_wall_estimate.estimated_viscous_torque_nm > 0.0


def test_exports_integrated_workflow_report_to_json(inputs, tmp_path) -> None:
    report = run_bearing_engineering_workflow(inputs)
    output = tmp_path / "engineering-report.json"

    export_simulation_report(report, output)
    payload = json.loads(output.read_text(encoding="utf-8"))

    assert payload["report_type"] == "BearingEngineeringWorkflowReport"
    assert payload["data"]["live_cfd_run_completed"] is False
    assert payload["data"]["accepted"] is True
