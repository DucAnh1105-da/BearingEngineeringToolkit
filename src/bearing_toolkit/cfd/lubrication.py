# SPDX-License-Identifier: Apache-2.0
"""Preliminary internal-flow calculations for bearing lubrication passages."""

from dataclasses import dataclass
from math import isfinite


def _require_positive(name: str, value: float) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{name} must be a finite positive value")


@dataclass(frozen=True, slots=True)
class LubricantProperties:
    """Constant Newtonian lubricant properties in SI units.

    Properties are evaluated at one representative temperature. This model
    does not account for viscosity-temperature dependence or non-Newtonian
    behavior.
    """

    name: str
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    specific_heat_j_kgk: float
    thermal_conductivity_w_mk: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must not be empty")
        for field_name in (
            "density_kg_m3",
            "dynamic_viscosity_pa_s",
            "specific_heat_j_kgk",
            "thermal_conductivity_w_mk",
        ):
            _require_positive(field_name, getattr(self, field_name))


@dataclass(frozen=True, slots=True)
class FlowPassage:
    """Cross-section data for a stationary flow passage.

    The wetted perimeter includes every boundary in contact with the fluid.
    """

    cross_section_area_m2: float
    wetted_perimeter_m: float

    def __post_init__(self) -> None:
        _require_positive("cross_section_area_m2", self.cross_section_area_m2)
        _require_positive("wetted_perimeter_m", self.wetted_perimeter_m)

    @property
    def hydraulic_diameter_m(self) -> float:
        """Return four times flow area divided by wetted perimeter."""
        return 4.0 * self.cross_section_area_m2 / self.wetted_perimeter_m


@dataclass(frozen=True, slots=True)
class InternalFlowResult:
    """Derived quantities for a steady, incompressible passage flow."""

    mean_velocity_m_s: float
    hydraulic_diameter_m: float
    reynolds_number: float
    mass_flow_rate_kg_s: float


def calculate_internal_flow(
    lubricant: LubricantProperties,
    passage: FlowPassage,
    volumetric_flow_rate_m3_s: float,
) -> InternalFlowResult:
    """Calculate mean velocity, hydraulic diameter, Reynolds number and mass flow.

    Assumes steady, incompressible flow with constant properties and a known
    cross-section-average volumetric flow rate. Reynolds number is based on
    hydraulic diameter, making it a preliminary indicator for non-circular
    passages rather than a complete bearing-flow model.
    """
    if not isinstance(lubricant, LubricantProperties):
        raise TypeError("lubricant must be a LubricantProperties instance")
    if not isinstance(passage, FlowPassage):
        raise TypeError("passage must be a FlowPassage instance")
    if (
        isinstance(volumetric_flow_rate_m3_s, bool)
        or not isinstance(volumetric_flow_rate_m3_s, (int, float))
        or not isfinite(volumetric_flow_rate_m3_s)
        or volumetric_flow_rate_m3_s < 0.0
    ):
        raise ValueError("volumetric_flow_rate_m3_s must be finite and non-negative")

    velocity = volumetric_flow_rate_m3_s / passage.cross_section_area_m2
    hydraulic_diameter = passage.hydraulic_diameter_m
    reynolds = (
        lubricant.density_kg_m3
        * velocity
        * hydraulic_diameter
        / lubricant.dynamic_viscosity_pa_s
    )
    mass_flow = lubricant.density_kg_m3 * volumetric_flow_rate_m3_s

    return InternalFlowResult(
        mean_velocity_m_s=velocity,
        hydraulic_diameter_m=hydraulic_diameter,
        reynolds_number=reynolds,
        mass_flow_rate_kg_s=mass_flow,
    )
