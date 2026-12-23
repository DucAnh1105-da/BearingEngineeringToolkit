# SPDX-License-Identifier: Apache-2.0
"""Parameter sweeps for the analytical laminar circular-pipe benchmark."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite, pi

from bearing_toolkit.cfd.lubrication import LubricantProperties
from bearing_toolkit.cfd.pressure_drop import (
    CircularOilFeedPassage,
    calculate_laminar_pressure_drop,
)


@dataclass(frozen=True, slots=True)
class LaminarPipeBenchmarkPoint:
    """One operating point; non-laminar points are retained but not evaluated."""

    diameter_m: float
    length_m: float
    volumetric_flow_rate_m3_s: float
    mean_velocity_m_s: float
    reynolds_number: float
    regime: str
    pressure_drop_pa: float | None
    wall_shear_stress_pa: float | None


@dataclass(frozen=True, slots=True)
class LaminarPipeBenchmark:
    """A deterministic parametric sweep and its model assumptions."""

    points: tuple[LaminarPipeBenchmarkPoint, ...]
    transition_reynolds_number: float
    assumptions: tuple[str, ...]


def _positive_values(name: str, values: Sequence[float]) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise TypeError(f"{name} must be a non-empty numeric sequence")
    if not values:
        raise ValueError(f"{name} must not be empty")
    normalized: list[float] = []
    for value in values:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0.0
        ):
            raise ValueError(f"{name} values must be finite and positive")
        normalized.append(float(value))
    return tuple(normalized)


def run_laminar_pipe_parametric_study(
    lubricant: LubricantProperties,
    diameters_m: Sequence[float],
    lengths_m: Sequence[float],
    volumetric_flow_rates_m3_s: Sequence[float],
    transition_reynolds_number: float = 2300.0,
) -> LaminarPipeBenchmark:
    """Evaluate the Cartesian product of pipe dimensions and flow rates.

    Hagen–Poiseuille pressure loss is calculated only where Reynolds number is
    below the configured screening threshold. Higher-Reynolds-number points are
    retained with regime="outside_laminar_range" and no pressure-loss result;
    this function does not substitute an unvalidated turbulent-flow correlation.

    The model assumes a straight, rigid, circular tube, Newtonian incompressible
    fluid, constant properties, and fully developed steady flow. Entrance,
    fitting, bend, elevation, thermal, and rotating-wall effects are excluded.
    """
    if not isinstance(lubricant, LubricantProperties):
        raise TypeError("lubricant must be a LubricantProperties instance")
    diameters = _positive_values("diameters_m", diameters_m)
    lengths = _positive_values("lengths_m", lengths_m)
    flow_rates = _positive_values(
        "volumetric_flow_rates_m3_s", volumetric_flow_rates_m3_s
    )
    if (
        isinstance(transition_reynolds_number, bool)
        or not isinstance(transition_reynolds_number, (int, float))
        or not isfinite(transition_reynolds_number)
        or transition_reynolds_number <= 0.0
    ):
        raise ValueError("transition_reynolds_number must be finite and positive")

    points: list[LaminarPipeBenchmarkPoint] = []
    for diameter in diameters:
        area = pi * diameter**2 / 4.0
        for length in lengths:
            passage = CircularOilFeedPassage(
                diameter_m=diameter,
                length_m=length,
            )
            for flow_rate in flow_rates:
                velocity = flow_rate / area
                reynolds = (
                    lubricant.density_kg_m3
                    * velocity
                    * diameter
                    / lubricant.dynamic_viscosity_pa_s
                )
                if reynolds < transition_reynolds_number:
                    pressure = calculate_laminar_pressure_drop(
                        lubricant,
                        passage,
                        flow_rate,
                        transition_reynolds_number=transition_reynolds_number,
                    )
                    points.append(
                        LaminarPipeBenchmarkPoint(
                            diameter_m=diameter,
                            length_m=length,
                            volumetric_flow_rate_m3_s=flow_rate,
                            mean_velocity_m_s=pressure.mean_velocity_m_s,
                            reynolds_number=pressure.reynolds_number,
                            regime="laminar",
                            pressure_drop_pa=pressure.pressure_drop_pa,
                            wall_shear_stress_pa=pressure.wall_shear_stress_pa,
                        )
                    )
                else:
                    points.append(
                        LaminarPipeBenchmarkPoint(
                            diameter_m=diameter,
                            length_m=length,
                            volumetric_flow_rate_m3_s=flow_rate,
                            mean_velocity_m_s=velocity,
                            reynolds_number=reynolds,
                            regime="outside_laminar_range",
                            pressure_drop_pa=None,
                            wall_shear_stress_pa=None,
                        )
                    )

    return LaminarPipeBenchmark(
        points=tuple(points),
        transition_reynolds_number=float(transition_reynolds_number),
        assumptions=(
            "steady",
            "incompressible",
            "Newtonian fluid",
            "constant lubricant properties",
            "fully developed circular-pipe flow",
            "stationary no-slip wall",
            "no entrance, fitting, bend, or elevation losses",
        ),
    )
