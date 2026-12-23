# SPDX-License-Identifier: Apache-2.0
"""Temperature-dependent lubricant properties using ASTM D341 viscosity interpolation."""

from dataclasses import dataclass
from math import isfinite, log10

from bearing_toolkit.cfd.lubrication import LubricantProperties


def _finite_number(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def _positive_number(name: str, value: float) -> None:
    _finite_number(name, value)
    if value <= 0.0:
        raise ValueError(f"{name} must be positive")


@dataclass(frozen=True, slots=True)
class TemperatureDependentLubricantState:
    """Lubricant properties evaluated at one temperature."""

    temperature_c: float
    kinematic_viscosity_m2_s: float
    dynamic_viscosity_pa_s: float
    density_kg_m3: float

    @property
    def kinematic_viscosity_cst(self) -> float:
        """Return kinematic viscosity in centistokes."""
        return self.kinematic_viscosity_m2_s * 1.0e6


@dataclass(frozen=True, slots=True)
class LubricantTemperatureModel:
    """Two-point ASTM D341 (Walther) viscosity-temperature model.

    Kinematic viscosity inputs use cSt and temperatures use degrees Celsius.
    ASTM D341's common Walther form is applied to absolute temperature:
    log10(log10(nu + 0.7)) = A - B*log10(T), with nu in cSt and T in kelvin.

    Density is optionally corrected using a constant volumetric expansion
    coefficient relative to a stated reference temperature. The model is
    restricted to the supplied viscosity-temperature interval; it does not
    silently extrapolate.
    """

    base_properties: LubricantProperties
    low_temperature_c: float
    low_kinematic_viscosity_cst: float
    high_temperature_c: float
    high_kinematic_viscosity_cst: float
    density_reference_temperature_c: float = 40.0
    volumetric_expansion_coefficient_per_k: float = 0.0007

    def __post_init__(self) -> None:
        if not isinstance(self.base_properties, LubricantProperties):
            raise TypeError("base_properties must be LubricantProperties")
        for name in (
            "low_temperature_c",
            "high_temperature_c",
            "density_reference_temperature_c",
            "volumetric_expansion_coefficient_per_k",
        ):
            _finite_number(name, getattr(self, name))
        for name in (
            "low_kinematic_viscosity_cst",
            "high_kinematic_viscosity_cst",
        ):
            _positive_number(name, getattr(self, name))
        if self.low_temperature_c >= self.high_temperature_c:
            raise ValueError("low_temperature_c must be below high_temperature_c")
        if self.low_kinematic_viscosity_cst <= self.high_kinematic_viscosity_cst:
            raise ValueError(
                "low-temperature viscosity must exceed high-temperature viscosity"
            )
        if self.volumetric_expansion_coefficient_per_k < 0.0:
            raise ValueError("volumetric expansion coefficient must be non-negative")
        if 1.0 + self.volumetric_expansion_coefficient_per_k * (
            self.low_temperature_c - self.density_reference_temperature_c
        ) <= 0.0:
            raise ValueError("density correction is non-physical at the low temperature")

    @staticmethod
    def _walther_coordinate(kinematic_viscosity_cst: float) -> float:
        return log10(log10(kinematic_viscosity_cst + 0.7))

    def evaluate(self, temperature_c: float) -> TemperatureDependentLubricantState:
        """Evaluate viscosity and density at a temperature inside the data range."""
        _finite_number("temperature_c", temperature_c)
        if not self.low_temperature_c <= temperature_c <= self.high_temperature_c:
            raise ValueError(
                "temperature_c is outside the supplied viscosity data range "
                f"[{self.low_temperature_c}, {self.high_temperature_c}] °C"
            )

        low_kelvin = self.low_temperature_c + 273.15
        high_kelvin = self.high_temperature_c + 273.15
        temperature_kelvin = temperature_c + 273.15
        low_y = self._walther_coordinate(self.low_kinematic_viscosity_cst)
        high_y = self._walther_coordinate(self.high_kinematic_viscosity_cst)
        slope = (high_y - low_y) / (log10(high_kelvin) - log10(low_kelvin))
        intercept = low_y - slope * log10(low_kelvin)
        walther_y = intercept + slope * log10(temperature_kelvin)
        viscosity_cst = 10.0 ** (10.0**walther_y) - 0.7
        if not isfinite(viscosity_cst) or viscosity_cst <= 0.0:
            raise ValueError("viscosity correlation produced a non-physical result")

        density_denominator = 1.0 + self.volumetric_expansion_coefficient_per_k * (
            temperature_c - self.density_reference_temperature_c
        )
        if density_denominator <= 0.0:
            raise ValueError("density correction produced a non-physical result")
        density = self.base_properties.density_kg_m3 / density_denominator
        kinematic_viscosity = viscosity_cst * 1.0e-6
        dynamic_viscosity = density * kinematic_viscosity

        return TemperatureDependentLubricantState(
            temperature_c=float(temperature_c),
            kinematic_viscosity_m2_s=kinematic_viscosity,
            dynamic_viscosity_pa_s=dynamic_viscosity,
            density_kg_m3=density,
        )

    def lubricant_properties_at(self, temperature_c: float) -> LubricantProperties:
        """Return the existing constant-property model evaluated at a temperature."""
        state = self.evaluate(temperature_c)
        return LubricantProperties(
            name=f"{self.base_properties.name} at {temperature_c:g} °C",
            density_kg_m3=state.density_kg_m3,
            dynamic_viscosity_pa_s=state.dynamic_viscosity_pa_s,
            specific_heat_j_kgk=self.base_properties.specific_heat_j_kgk,
            thermal_conductivity_w_mk=self.base_properties.thermal_conductivity_w_mk,
        )
