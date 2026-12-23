# SPDX-License-Identifier: Apache-2.0
"""Laminar pressure-drop model for a straight circular oil-feed passage."""

from dataclasses import dataclass
from math import isfinite, pi

from bearing_toolkit.cfd.lubrication import LubricantProperties


@dataclass(frozen=True, slots=True)
class CircularOilFeedPassage:
    """Geometry of a straight, constant-diameter circular oil-feed passage."""

    diameter_m: float
    length_m: float

    def __post_init__(self) -> None:
        for name, value in (
            ("diameter_m", self.diameter_m),
            ("length_m", self.length_m),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{name} must be a finite positive value")


@dataclass(frozen=True, slots=True)
class LaminarPressureDropResult:
    """Pressure loss and wall quantities for fully developed laminar pipe flow."""

    pressure_drop_pa: float
    reynolds_number: float
    mean_velocity_m_s: float
    wall_shear_stress_pa: float


def calculate_laminar_pressure_drop(
    lubricant: LubricantProperties,
    passage: CircularOilFeedPassage,
    volumetric_flow_rate_m3_s: float,
    transition_reynolds_number: float = 2300.0,
) -> LaminarPressureDropResult:
    """Calculate fully developed laminar pressure loss using Hagen-Poiseuille.

    The model assumes a straight, rigid, circular tube, Newtonian incompressible
    fluid, constant properties, and fully developed steady laminar flow. It
    excludes entrance effects, fittings, bends, elevation changes, and rotating
    bearing surfaces. The conventional pipe-flow screening limit is Re < 2300;
    transition is not a universal sharp boundary.
    """
    if not isinstance(lubricant, LubricantProperties):
        raise TypeError("lubricant must be a LubricantProperties instance")
    if not isinstance(passage, CircularOilFeedPassage):
        raise TypeError("passage must be a CircularOilFeedPassage instance")
    for name, value in (
        ("volumetric_flow_rate_m3_s", volumetric_flow_rate_m3_s),
        ("transition_reynolds_number", transition_reynolds_number),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value < 0.0
        ):
            raise ValueError(f"{name} must be finite and non-negative")
    if transition_reynolds_number == 0.0:
        raise ValueError("transition_reynolds_number must be positive")

    area = pi * passage.diameter_m**2 / 4.0
    velocity = volumetric_flow_rate_m3_s / area
    reynolds = (
        lubricant.density_kg_m3
        * velocity
        * passage.diameter_m
        / lubricant.dynamic_viscosity_pa_s
    )
    if reynolds >= transition_reynolds_number:
        raise ValueError(
            "laminar pressure-drop model requires Reynolds number below "
            f"{transition_reynolds_number:g}; calculated Re={reynolds:.6g}"
        )

    pressure_drop = (
        128.0
        * lubricant.dynamic_viscosity_pa_s
        * passage.length_m
        * volumetric_flow_rate_m3_s
        / (pi * passage.diameter_m**4)
    )
    wall_shear_stress = (
        pressure_drop * passage.diameter_m / (4.0 * passage.length_m)
    )

    return LaminarPressureDropResult(
        pressure_drop_pa=pressure_drop,
        reynolds_number=reynolds,
        mean_velocity_m_s=velocity,
        wall_shear_stress_pa=wall_shear_stress,
    )
