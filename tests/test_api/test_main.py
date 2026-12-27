from __future__ import annotations

import pytest
from fastapi import HTTPException

from bearing_toolkit.web_api import BearingFrequencyRequest, bearing_frequencies, health


def _payload(**overrides: object) -> BearingFrequencyRequest:
    values: dict[str, object] = {
        "designation": "TEST-6205",
        "bearing_type": "ball",
        "bore_diameter_m": 0.025,
        "outside_diameter_m": 0.052,
        "width_m": 0.015,
        "pitch_diameter_m": 0.0385,
        "rolling_element_diameter_m": 0.00794,
        "rolling_element_count": 9,
        "contact_angle_deg": 0.0,
        "shaft_speed_rpm": 1800.0,
    }
    values.update(overrides)
    return BearingFrequencyRequest(**values)


def test_health_reports_package_version() -> None:
    result = health()
    assert result["status"] == "ok"
    assert result["version"]


def test_bearing_frequency_endpoint_matches_toolkit_model() -> None:
    response = bearing_frequencies(_payload())
    frequencies = response["frequencies"]
    assert frequencies["shaft_frequency_hz"] == pytest.approx(30.0)
    assert frequencies["ball_pass_frequency_outer_hz"] > 0
    assert frequencies["ball_pass_frequency_inner_hz"] > frequencies[
        "ball_pass_frequency_outer_hz"
    ]
    assert frequencies["ball_spin_frequency_hz"] > 0
    assert response["bearing"]["designation"] == "TEST-6205"
    assert len(response["assumptions"]) == 3


def test_endpoint_rejects_non_ball_frequency_model() -> None:
    with pytest.raises(HTTPException) as error:
        bearing_frequencies(_payload(bearing_type="roller"))
    assert error.value.status_code == 422


def test_request_rejects_invalid_geometry_values() -> None:
    with pytest.raises(ValueError):
        _payload(rolling_element_count=2)
