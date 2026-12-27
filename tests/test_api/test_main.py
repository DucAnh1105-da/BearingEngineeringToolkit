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


def test_vibration_analysis_returns_time_and_frequency_metrics() -> None:
    import math

    from bearing_toolkit.web_api import VibrationAnalysisRequest, analyze_vibration

    sample_rate = 1024.0
    samples = [
        2.5 + 1.25 * math.sin(2.0 * math.pi * 64.0 * index / sample_rate)
        for index in range(1024)
    ]
    response = analyze_vibration(
        VibrationAnalysisRequest(sampling_rate_hz=sample_rate, samples=samples)
    )
    assert response["sample_count"] == 1024
    assert response["time_domain"]["mean"] == pytest.approx(2.5, abs=1e-12)
    assert response["time_domain"]["rms"] == pytest.approx(1.25 / math.sqrt(2), rel=1e-3)
    assert response["dominant_peaks"][0]["frequency_hz"] == pytest.approx(64.0)
    assert response["frequency_resolution_hz"] == pytest.approx(1.0)
    assert response["nyquist_frequency_hz"] == pytest.approx(512.0)


def test_vibration_analysis_rejects_non_finite_samples() -> None:
    from bearing_toolkit.web_api import VibrationAnalysisRequest, analyze_vibration

    payload = VibrationAnalysisRequest(
        sampling_rate_hz=100.0,
        samples=[0.0] * 15 + [float("nan")],
    )
    with pytest.raises(HTTPException) as error:
        analyze_vibration(payload)
    assert error.value.status_code == 422


def test_vibration_envelope_psd_bands_and_order_analysis() -> None:
    import math

    from bearing_toolkit.web_api import VibrationAnalysisRequest, analyze_vibration

    sample_rate = 16_384.0
    shaft_speed_rpm = 1800.0
    samples = []
    for index in range(4096):
        time_s = index / sample_rate
        modulation = 1.0 + 0.6 * math.sin(2.0 * math.pi * 30.0 * time_s)
        carrier = math.sin(2.0 * math.pi * 2000.0 * time_s)
        samples.append(modulation * carrier)
    response = analyze_vibration(
        VibrationAnalysisRequest(
            sampling_rate_hz=sample_rate,
            samples=samples,
            shaft_speed_rpm=shaft_speed_rpm,
            envelope_low_hz=1500.0,
            envelope_high_hz=2500.0,
        )
    )
    assert response["envelope_analysis"]["available"] is True
    envelope_peak = response["envelope_analysis"]["dominant_peaks"][0]
    assert envelope_peak["frequency_hz"] == pytest.approx(30.0, abs=5.0)
    assert response["welch_psd"]
    assert response["spectral_features"]["centroid_hz"] > 0
    assert response["band_rms"]
    assert response["order_spectrum"]
    order_peak = max(response["order_spectrum"], key=lambda item: item["amplitude"])
    assert order_peak["order"] == pytest.approx(2000.0 / 30.0, abs=1.0)


def test_vibration_envelope_reports_invalid_carrier_band() -> None:
    from bearing_toolkit.web_api import VibrationAnalysisRequest, analyze_vibration

    response = analyze_vibration(
        VibrationAnalysisRequest(
            sampling_rate_hz=100.0,
            samples=[float(index % 3) for index in range(128)],
            envelope_low_hz=500.0,
            envelope_high_hz=10_000.0,
        )
    )
    assert response["envelope_analysis"]["available"] is False
    assert response["envelope_analysis"]["spectrum"] == []


@pytest.mark.parametrize("mesh_format", ["msh", "neu"])
def test_gmsh_mesh_generation_endpoint_returns_mesh_file(mesh_format: str, tmp_path) -> None:
    from fastapi.testclient import TestClient

    from bearing_toolkit.web_api import app

    response = TestClient(app).post(
        "/api/v1/mesh/generate",
        json={
            "diameter_m": 0.02,
            "length_m": 0.04,
            "target_size_m": 0.01,
            "mesh_format": mesh_format,
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-disposition"].endswith(f'"circular-pipe.{mesh_format}"')
    assert int(response.headers["x-mesh-node-count"]) > 0
    assert int(response.headers["x-mesh-volume-element-count"]) > 0
    assert response.content
    if mesh_format == "msh":
        import meshio

        mesh_path = tmp_path / "generated.msh"
        mesh_path.write_bytes(response.content)
        inspected = meshio.read(mesh_path)
        assert {"inlet", "outlet", "wall", "fluid"} <= set(inspected.field_data)


def test_mesh_generation_rejects_unsupported_export_format() -> None:
    from pydantic import ValidationError

    from bearing_toolkit.web_api import MeshGenerationRequest

    with pytest.raises(ValidationError):
        MeshGenerationRequest(
            diameter_m=0.02,
            length_m=0.04,
            target_size_m=0.01,
            mesh_format="stl",
        )


def test_mesh_generation_rejects_excessive_element_budget() -> None:
    from pydantic import ValidationError

    from bearing_toolkit.web_api import MeshGenerationRequest

    with pytest.raises(ValidationError, match="too fine"):
        MeshGenerationRequest(
            diameter_m=2.0,
            length_m=20.0,
            target_size_m=0.0001,
            mesh_format="msh",
        )
