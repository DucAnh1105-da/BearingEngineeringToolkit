import pytest

from bearing_toolkit.cfd import (
    load_rotating_wall_torque_csv,
    validate_rotating_wall_torque_csv,
)


def _history(tmp_path, torques: str):
    path = tmp_path / "rotor.csv"
    path.write_text(f"iteration,torque_nm\\n{torques}", encoding="utf-8")
    return load_rotating_wall_torque_csv(path)


def test_integrated_validation_passes_when_stable_and_within_tolerance(tmp_path) -> None:
    history = _history(tmp_path, "10,-0.100\\n20,-0.101\\n30,-0.1005\\n")
    report = validate_rotating_wall_torque_csv(
        history, 0.1005, window_size=3,
        max_relative_range_percent=2.0,
        relative_error_limit_percent=1.0,
    )
    assert report.passed
    assert report.history_assessment.stable
    assert report.torque_comparison.passed
    assert report.to_dict()["passed"]


def test_integrated_validation_fails_if_monitor_is_unstable(tmp_path) -> None:
    history = _history(tmp_path, "10,-0.1\\n20,-0.2\\n30,-0.1\\n")
    report = validate_rotating_wall_torque_csv(
        history, 0.1, window_size=3,
        max_relative_range_percent=2.0,
        relative_error_limit_percent=100.0,
    )
    assert not report.passed
    assert not report.history_assessment.stable
    assert report.torque_comparison.passed


def test_integrated_validation_fails_if_torque_error_is_too_large(tmp_path) -> None:
    history = _history(tmp_path, "10,-0.2\\n20,-0.201\\n30,-0.2005\\n")
    report = validate_rotating_wall_torque_csv(
        history, 0.1, window_size=3,
        max_relative_range_percent=2.0,
        relative_error_limit_percent=5.0,
    )
    assert report.history_assessment.stable
    assert not report.torque_comparison.passed
    assert not report.passed


def test_integrated_validation_rejects_wrong_history_type() -> None:
    with pytest.raises(TypeError, match="RotatingWallTorqueCsvData"):
        validate_rotating_wall_torque_csv("not a history", 0.1)
