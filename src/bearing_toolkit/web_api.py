"""HTTP API exposing selected Bearing Engineering Toolkit calculations."""

from __future__ import annotations

import math
import os
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError

from bearing_toolkit import __version__
from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.dynamics.frequencies import calculate_bearing_frequencies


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


class VibrationAnalysisRequest(BaseModel):
    sampling_rate_hz: float = Field(gt=0, le=2_000_000)
    samples: list[float] = Field(min_length=16, max_length=65_536)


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
        "method": {
            "detrending": "mean removal",
            "window": "Hann",
            "amplitude_scaling": "single-sided; coherent-gain corrected",
            "kurtosis": "Pearson kurtosis (Gaussian reference = 3)",
        },
        "limitations": [
            "FFT peak amplitudes depend on record length, windowing, and spectral leakage.",
            "Kurtosis and crest factor are screening indicators, not standalone fault diagnoses.",
            "Envelope demodulation and automated fault classification are not included.",
        ],
    }
