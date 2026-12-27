"""HTTP API exposing selected Bearing Engineering Toolkit calculations."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from threading import Lock
from typing import Annotated, Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import numpy as np
from pydantic import BaseModel, Field, ValidationError, model_validator
from starlette.background import BackgroundTask

from bearing_toolkit import __version__
from bearing_toolkit.cfd.mesh import (
    CircularPipeMeshConfig,
    generate_circular_pipe_mesh,
    generate_circular_pipe_neutral_mesh,
)
from bearing_toolkit.cfd.pressure_drop import CircularOilFeedPassage
from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.dynamics.frequencies import calculate_bearing_frequencies
from bearing_toolkit.web_cae import (
    CfdCaseRequest,
    GridConvergenceRequest,
    PipeFlowRequest,
    RefinementPlanRequest,
    RotatingGapRequest,
    analyze_cfd_field_csv,
    analyze_grid_convergence,
    analyze_laminar_pipe,
    analyze_rotating_gap,
    build_refinement_plan,
    inspect_mesh_bytes,
    solver_capabilities,
    validate_cfd_case,
)


class BearingFrequencyRequest(BaseModel):
    designation: str = Field(min_length=1, max_length=80)
    bearing_type: str = Field(default="ball", min_length=1, max_length=40)
    bore_diameter_m: float = Field(gt=0)
    outside_diameter_m: float = Field(gt=0)
    width_m: float = Field(gt=0)
    pitch_diameter_m: float = Field(gt=0)
    rolling_element_diameter_m: float = Field(gt=0)
    rolling_element_count: int = Field(ge=3, le=200)
    contact_angle_deg: float = Field(ge=0, lt=90)
    shaft_speed_rpm: float = Field(gt=0)


class MeshGenerationRequest(BaseModel):
    diameter_m: float = Field(gt=0, le=2.0)
    length_m: float = Field(gt=0, le=20.0)
    target_size_m: float = Field(gt=1e-5, le=0.25)
    mesh_format: str = Field(default="msh", pattern="^(msh|neu)$")

    @model_validator(mode="after")
    def validate_mesh_budget(self) -> MeshGenerationRequest:
        estimated_elements = (
            np.pi * (self.diameter_m / 2.0) ** 2 * self.length_m
            / self.target_size_m**3
            * 6.0
        )
        if not np.isfinite(estimated_elements) or estimated_elements > 300_000:
            raise ValueError(
                "Requested mesh is too fine for the hosted generator; "
                "increase target element size to keep the estimated count below 300,000."
            )
        return self


class VibrationAnalysisRequest(BaseModel):
    sampling_rate_hz: float = Field(gt=0, le=2_000_000)
    samples: list[float] = Field(min_length=16, max_length=65_536)
    shaft_speed_rpm: float | None = Field(default=None, gt=0, le=1_000_000)
    envelope_low_hz: float = Field(default=500.0, ge=0)
    envelope_high_hz: float = Field(default=10_000.0, gt=0)


GMSH_GENERATION_LOCK = Lock()


app = FastAPI(
    title="Bearing Engineering Toolkit API",
    version=__version__,
    description="HTTP adapter for analytical bearing and vibration calculations.",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
    expose_headers=["X-Mesh-Node-Count", "X-Mesh-Volume-Element-Count", "X-Mesh-Format"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "bearing-engineering-toolkit-api", "version": __version__}


@app.get("/api/v1")
def api_info() -> dict[str, Any]:
    return {
        "name": "Bearing Engineering Toolkit API",
        "version": __version__,
        "available_calculations": [
            "bearing-characteristic-frequencies",
            "vibration-time-and-frequency-domain-analysis",
            "envelope-demodulation-and-envelope-spectrum",
            "welch-power-spectral-density-and-spectral-features",
            "frequency-band-rms-and-constant-speed-order-spectrum",
            "mesh-upload-inspection-and-quality-metrics",
            "gmsh-circular-pipe-volume-mesh-generation-in-msh-and-gambit-neutral-formats",
            "mesh-refinement-planning-and-boundary-layer-sizing",
            "cfd-case-boundary-validation",
            "laminar-pipe-and-rotating-gap-analytical-estimates",
            "cfd-exported-field-csv-postprocessing",
            "three-grid-richardson-extrapolation-and-grid-convergence-index",
        ],
        "solver_execution": "not exposed by this API",
    }


@app.post("/api/v1/bearing/frequencies")
def bearing_frequencies(payload: BearingFrequencyRequest) -> dict[str, Any]:
    try:
        bearing = BearingGeometry(
            designation=payload.designation,
            bearing_type=payload.bearing_type,
            bore_diameter_m=payload.bore_diameter_m,
            outside_diameter_m=payload.outside_diameter_m,
            width_m=payload.width_m,
            pitch_diameter_m=payload.pitch_diameter_m,
            rolling_element_diameter_m=payload.rolling_element_diameter_m,
            rolling_element_count=payload.rolling_element_count,
            contact_angle_deg=payload.contact_angle_deg,
        )
        result = calculate_bearing_frequencies(bearing, payload.shaft_speed_rpm)
    except (TypeError, ValueError, ValidationError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "bearing": {
            "designation": bearing.designation,
            "bearing_type": bearing.bearing_type,
            "pitch_diameter_m": bearing.pitch_diameter_m,
            "rolling_element_diameter_m": bearing.rolling_element_diameter_m,
            "rolling_element_count": bearing.rolling_element_count,
            "contact_angle_deg": bearing.contact_angle_deg,
            "shaft_speed_rpm": payload.shaft_speed_rpm,
        },
        "frequencies": {
            "shaft_frequency_hz": result.shaft_frequency_hz,
            "fundamental_train_frequency_hz": result.fundamental_train_frequency_hz,
            "ball_pass_frequency_outer_hz": result.ball_pass_frequency_outer_hz,
            "ball_pass_frequency_inner_hz": result.ball_pass_frequency_inner_hz,
            "ball_spin_frequency_hz": result.ball_spin_frequency_hz,
        },
        "assumptions": [
            "Ball-bearing characteristic-frequency model.",
            "Inner ring rotates and outer ring is stationary.",
            "Ideal pure rolling without slip.",
        ],
    }


@app.post("/api/v1/vibration/analyze")
def analyze_vibration(payload: VibrationAnalysisRequest) -> dict[str, Any]:
    """Calculate time-domain indicators and a window-corrected single-sided FFT."""
    values = np.asarray(payload.samples, dtype=np.float64)
    if not np.all(np.isfinite(values)):
        raise HTTPException(status_code=422, detail="Signal samples must all be finite numbers.")

    sample_count = int(values.size)
    mean_value = float(np.mean(values))
    centered = values - mean_value
    peak = float(np.max(np.abs(centered)))
    rms = float(np.sqrt(np.mean(np.square(centered))))
    peak_to_peak = float(np.ptp(values))
    crest_factor = peak / rms if rms > 0 else 0.0
    variance = float(np.mean(np.square(centered)))
    kurtosis = (
        float(np.mean(np.power(centered, 4)) / (variance**2))
        if variance > 0
        else 0.0
    )

    window = np.hanning(sample_count)
    coherent_gain = float(np.mean(window))
    spectrum = np.fft.rfft(centered * window)
    amplitudes = np.abs(spectrum) / (sample_count * coherent_gain)
    if sample_count % 2 == 0:
        amplitudes[1:-1] *= 2.0
    else:
        amplitudes[1:] *= 2.0
    frequencies = np.fft.rfftfreq(sample_count, d=1.0 / payload.sampling_rate_hz)

    candidates = [
        index
        for index in range(1, len(amplitudes) - 1)
        if amplitudes[index] >= amplitudes[index - 1]
        and amplitudes[index] > amplitudes[index + 1]
    ]
    candidates.sort(key=lambda index: amplitudes[index], reverse=True)
    peaks = [
        {"frequency_hz": float(frequencies[index]), "amplitude": float(amplitudes[index])}
        for index in candidates[:8]
    ]

    # Welch-style averaged PSD reduces the variance of a single-record periodogram.
    segment_length = min(2048, 2 ** int(np.floor(np.log2(sample_count))))
    segment_length = max(16, segment_length)
    segment_step = max(1, segment_length // 2)
    psd_window = np.hanning(segment_length)
    psd_scale = payload.sampling_rate_hz * float(np.sum(psd_window**2))
    psd_segments = []
    for start in range(0, sample_count - segment_length + 1, segment_step):
        segment = centered[start : start + segment_length]
        transformed = np.fft.rfft(segment * psd_window)
        density = np.abs(transformed) ** 2 / psd_scale
        if segment_length % 2 == 0:
            density[1:-1] *= 2.0
        else:
            density[1:] *= 2.0
        psd_segments.append(density)
    psd = np.mean(psd_segments, axis=0)
    psd_frequency = np.fft.rfftfreq(segment_length, d=1.0 / payload.sampling_rate_hz)

    positive_amplitudes = amplitudes[1:]
    positive_frequencies = frequencies[1:]
    amplitude_sum = float(np.sum(positive_amplitudes))
    spectral_centroid = (
        float(np.sum(positive_frequencies * positive_amplitudes) / amplitude_sum)
        if amplitude_sum > 0
        else 0.0
    )
    power_sum = float(np.sum(positive_amplitudes**2))
    spectral_rms_frequency = (
        float(np.sqrt(np.sum((positive_frequencies**2) * positive_amplitudes**2) / power_sum))
        if power_sum > 0
        else 0.0
    )
    normalized_power = positive_amplitudes**2
    spectral_flatness = (
        float(
            np.exp(np.mean(np.log(np.maximum(normalized_power, 1e-30))))
            / np.mean(normalized_power)
        )
        if np.any(normalized_power > 0)
        else 0.0
    )

    nyquist = payload.sampling_rate_hz / 2.0
    band_edges = [
        (10.0, 100.0),
        (100.0, 500.0),
        (500.0, 1_000.0),
        (1_000.0, 5_000.0),
        (5_000.0, 10_000.0),
    ]
    band_rms = []
    for lower, upper in band_edges:
        effective_upper = min(upper, nyquist)
        if lower >= effective_upper:
            continue
        mask = (frequencies >= lower) & (frequencies < effective_upper)
        band_rms.append({
            "band_hz": [lower, effective_upper],
            "rms": float(np.sqrt(np.sum(amplitudes[mask] ** 2) / 2.0)),
        })

    envelope_low = payload.envelope_low_hz
    envelope_high = min(payload.envelope_high_hz, nyquist)
    envelope_result: dict[str, Any] = {
        "available": False,
        "band_hz": [envelope_low, envelope_high],
        "spectrum": [],
        "dominant_peaks": [],
        "note": "Envelope analysis requires a valid carrier band below Nyquist.",
    }
    if 0.0 <= envelope_low < envelope_high <= nyquist and envelope_high > 0:
        full_spectrum = np.fft.rfft(centered)
        carrier_mask = (
            (np.fft.rfftfreq(sample_count, d=1.0 / payload.sampling_rate_hz) >= envelope_low)
            & (np.fft.rfftfreq(sample_count, d=1.0 / payload.sampling_rate_hz) <= envelope_high)
        )
        filtered = np.fft.irfft(full_spectrum * carrier_mask, n=sample_count)
        analytic_fft = np.fft.fft(filtered)
        hilbert_multiplier = np.zeros(sample_count)
        hilbert_multiplier[0] = 1.0
        if sample_count % 2 == 0:
            hilbert_multiplier[sample_count // 2] = 1.0
            hilbert_multiplier[1 : sample_count // 2] = 2.0
        else:
            hilbert_multiplier[1 : (sample_count + 1) // 2] = 2.0
        envelope = np.abs(np.fft.ifft(analytic_fft * hilbert_multiplier))
        envelope_centered = envelope - float(np.mean(envelope))
        envelope_window = np.hanning(sample_count)
        envelope_gain = float(np.mean(envelope_window))
        envelope_fft = np.fft.rfft(envelope_centered * envelope_window)
        envelope_amplitude = np.abs(envelope_fft) / (sample_count * envelope_gain)
        if sample_count % 2 == 0:
            envelope_amplitude[1:-1] *= 2.0
        else:
            envelope_amplitude[1:] *= 2.0
        envelope_frequency = np.fft.rfftfreq(sample_count, d=1.0 / payload.sampling_rate_hz)
        env_candidates = [
            index for index in range(1, len(envelope_amplitude) - 1)
            if envelope_amplitude[index] >= envelope_amplitude[index - 1]
            and envelope_amplitude[index] > envelope_amplitude[index + 1]
        ]
        env_candidates.sort(key=lambda index: envelope_amplitude[index], reverse=True)
        envelope_result = {
            "available": True,
            "band_hz": [envelope_low, envelope_high],
            "spectrum": [
                {"frequency_hz": float(freq), "amplitude": float(value)}
                for freq, value in zip(envelope_frequency[1:], envelope_amplitude[1:], strict=True)
            ],
            "dominant_peaks": [
                {
                    "frequency_hz": float(envelope_frequency[index]),
                    "amplitude": float(envelope_amplitude[index]),
                }
                for index in env_candidates[:8]
            ],
            "note": (
                "FFT band-pass followed by analytic-signal envelope and "
                "Hann-windowed spectrum; ideal frequency-domain filter."
            ),
        }

    order_spectrum = []
    if payload.shaft_speed_rpm is not None:
        shaft_frequency = payload.shaft_speed_rpm / 60.0
        order_spectrum = [
            {"order": float(frequency / shaft_frequency), "amplitude": float(amplitude)}
            for frequency, amplitude in zip(frequencies[1:], amplitudes[1:], strict=True)
        ]

    return {
        "sample_count": sample_count,
        "sampling_rate_hz": payload.sampling_rate_hz,
        "duration_s": (sample_count - 1) / payload.sampling_rate_hz,
        "frequency_resolution_hz": payload.sampling_rate_hz / sample_count,
        "nyquist_frequency_hz": payload.sampling_rate_hz / 2.0,
        "time_domain": {
            "mean": mean_value,
            "rms": rms,
            "peak": peak,
            "peak_to_peak": peak_to_peak,
            "crest_factor": crest_factor,
            "kurtosis": kurtosis,
        },
        "spectrum": [
            {"frequency_hz": float(frequency), "amplitude": float(amplitude)}
            for frequency, amplitude in zip(frequencies[1:], amplitudes[1:], strict=True)
        ],
        "dominant_peaks": peaks,
        "welch_psd": [
            {"frequency_hz": float(freq), "power_spectral_density": float(value)}
            for freq, value in zip(psd_frequency, psd, strict=True)
        ],
        "spectral_features": {
            "centroid_hz": spectral_centroid,
            "rms_frequency_hz": spectral_rms_frequency,
            "flatness": spectral_flatness,
        },
        "band_rms": band_rms,
        "envelope_analysis": envelope_result,
        "order_spectrum": order_spectrum,
        "shaft_speed_rpm": payload.shaft_speed_rpm,
        "method": {
            "detrending": "mean removal",
            "window": "Hann",
            "amplitude_scaling": "single-sided; coherent-gain corrected",
            "kurtosis": "Pearson kurtosis (Gaussian reference = 3)",
            "welch_psd": f"50% overlap; Hann window; {len(psd_segments)} averaged segments",
            "envelope": "Ideal FFT band-pass and Hilbert analytic-signal magnitude",
            "order_spectrum": (
                "Frequency axis divided by constant shaft frequency; "
                "not variable-speed order tracking"
            ),
        },
        "limitations": [
            "FFT peak amplitudes depend on record length, windowing, and spectral leakage.",
            "Kurtosis and crest factor are screening indicators, not standalone fault diagnoses.",
            "Envelope analysis uses an ideal FFT band-pass and requires a suitable carrier band.",
            "Order spectrum assumes constant shaft speed; variable-speed order tracking is absent.",
            "Band RMS values are approximate and depend on record resolution.",
            "Automated fault classification is not included.",
        ],
    }


@app.post("/api/v1/mesh/inspect")
async def mesh_inspect(file: Annotated[UploadFile, File()]) -> dict[str, Any]:
    """Inspect a supported mesh upload and return bounded preview and quality metrics."""
    filename = file.filename or "uploaded.msh"
    try:
        data = await file.read(20 * 1024 * 1024 + 1)
        return inspect_mesh_bytes(filename, data)
    except (ValueError, ImportError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await file.close()


@app.post("/api/v1/mesh/generate")
def mesh_generate(payload: MeshGenerationRequest) -> FileResponse:
    """Generate a straight circular pipe mesh with named CFD boundary zones."""
    temporary_directory = tempfile.mkdtemp(prefix="bearing-toolkit-mesh-")
    extension = payload.mesh_format
    output_path = Path(temporary_directory) / f"circular-pipe.{extension}"
    config = CircularPipeMeshConfig(
        passage=CircularOilFeedPassage(
            diameter_m=payload.diameter_m,
            length_m=payload.length_m,
        ),
        target_size_m=payload.target_size_m,
    )
    try:
        with GMSH_GENERATION_LOCK:
            result = (
                generate_circular_pipe_mesh(config, output_path)
                if extension == "msh"
                else generate_circular_pipe_neutral_mesh(config, output_path)
            )
        if result.volume_element_count <= 0 or not output_path.is_file():
            raise RuntimeError("Gmsh did not produce a non-empty volume mesh.")
        return FileResponse(
            path=output_path,
            filename=output_path.name,
            media_type="application/octet-stream",
            background=BackgroundTask(
                shutil.rmtree,
                temporary_directory,
                ignore_errors=True,
            ),
            headers={
                "X-Mesh-Node-Count": str(result.node_count),
                "X-Mesh-Volume-Element-Count": str(result.volume_element_count),
                "X-Mesh-Format": extension,
            },
        )
    except ImportError as exc:
        shutil.rmtree(temporary_directory, ignore_errors=True)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        shutil.rmtree(temporary_directory, ignore_errors=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@app.post("/api/v1/mesh/refinement-plan")
def mesh_refinement_plan(payload: RefinementPlanRequest) -> dict[str, Any]:
    return build_refinement_plan(payload)


@app.post("/api/v1/cfd/pipe/analyze")
def cfd_pipe_analyze(payload: PipeFlowRequest) -> dict[str, Any]:
    return analyze_laminar_pipe(payload)


@app.post("/api/v1/cfd/rotating-gap/analyze")
def cfd_rotating_gap_analyze(payload: RotatingGapRequest) -> dict[str, Any]:
    return analyze_rotating_gap(payload)


@app.post("/api/v1/cfd/case/validate")
def cfd_case_validate(payload: CfdCaseRequest) -> dict[str, Any]:
    return validate_cfd_case(payload)


@app.post("/api/v1/cfd/results/analyze")
async def cfd_results_analyze(file: Annotated[UploadFile, File()]) -> dict[str, Any]:
    filename = file.filename or "cfd-results.csv"
    try:
        data = await file.read(10 * 1024 * 1024 + 1)
        return analyze_cfd_field_csv(filename, data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await file.close()


@app.get("/api/v1/cfd/solver/capabilities")
def cfd_solver_capabilities() -> dict[str, Any]:
    return solver_capabilities()


@app.post("/api/v1/cfd/grid-convergence/analyze")
def cfd_grid_convergence_analyze(
    payload: GridConvergenceRequest,
) -> dict[str, Any]:
    return analyze_grid_convergence(payload)
