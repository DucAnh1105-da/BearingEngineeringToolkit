import pytest

from bearing_toolkit.cfd import RotatingWallFluentEvidenceManifest


def make_manifest(**overrides) -> RotatingWallFluentEvidenceManifest:
    values = {
        "fluent_version": "2026 R1",
        "pyfluent_version": "0.45.1",
        "case_file": "case/rotating_wall.cas.h5",
        "mesh_file": "mesh/rotating_wall.msh.h5",
        "rotor_wall_zone": "rotor-wall",
        "housing_wall_zone": "housing-wall",
        "torque_monitor_csv": "reports/rotor-torque.csv",
        "angular_velocity_rad_s": 120.0,
        "rotation_axis_origin_m": (0.0, 0.0, 0.0),
        "rotation_axis_direction": (0.0, 0.0, 1.0),
        "analytical_torque_nm": 0.12,
    }
    values.update(overrides)
    return RotatingWallFluentEvidenceManifest(**values)


def test_manifest_records_metadata_and_defaults_to_not_live_validated() -> None:
    manifest = make_manifest()

    assert manifest.live_solver_run_completed is False
    assert manifest.live_validation_passed is False
    assert manifest.to_dict()["fluent_version"] == "2026 R1"


def test_manifest_marks_completed_live_validation_only_when_passed() -> None:
    manifest = make_manifest(
        live_solver_run_completed=True,
        solver_iterations=500,
        validation_report_passed=True,
    )

    assert manifest.live_validation_passed is True


def test_completed_live_run_requires_iterations_and_validation_result() -> None:
    with pytest.raises(ValueError, match="solver_iterations"):
        make_manifest(live_solver_run_completed=True, validation_report_passed=True)
    with pytest.raises(ValueError, match="validation result"):
        make_manifest(live_solver_run_completed=True, solver_iterations=500)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("fluent_version", " ", "fluent_version"),
        ("rotor_wall_zone", "", "rotor_wall_zone"),
        ("analytical_torque_nm", -1.0, "non-negative"),
        ("angular_velocity_rad_s", float("nan"), "finite"),
        ("rotation_axis_direction", (0.0, 0.0, 0.0), "non-zero"),
        ("rotation_axis_origin_m", (0.0, 1.0), "three-component"),
        ("solver_iterations", -1, "non-negative integer"),
        ("live_solver_run_completed", 1, "boolean"),
    ],
)
def test_manifest_rejects_invalid_metadata(field, value, message) -> None:
    with pytest.raises(ValueError, match=message):
        make_manifest(**{field: value})


def test_manifest_requires_distinct_rotor_and_housing_zones() -> None:
    with pytest.raises(ValueError, match="must be different"):
        make_manifest(housing_wall_zone="rotor-wall")


def test_failed_live_validation_is_not_reported_as_passed() -> None:
    manifest = make_manifest(
        live_solver_run_completed=True,
        solver_iterations=250,
        validation_report_passed=False,
    )

    assert manifest.live_validation_passed is False
