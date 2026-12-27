"""HTTP API exposing selected Bearing Engineering Toolkit calculations."""

from __future__ import annotations

import os
from typing import Any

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


app = FastAPI(
    title="Bearing Engineering Toolkit API",
    version=__version__,
    description="HTTP adapter for selected analytical bearing calculations.",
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
        "available_calculations": ["bearing-characteristic-frequencies"],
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
