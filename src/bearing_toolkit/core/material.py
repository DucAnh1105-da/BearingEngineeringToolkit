# SPDX-License-Identifier: Apache-2.0
"""Isotropic material-property data model using SI units.

The properties are nominal constants. Temperature dependence, anisotropy,
plasticity, and fatigue data require separate models.
"""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class Material:
    """Immutable nominal material properties for preliminary engineering models."""

    name: str
    youngs_modulus_pa: float
    poissons_ratio: float
    density_kg_m3: float
    thermal_conductivity_w_mk: float
    specific_heat_j_kgk: float
    thermal_expansion_per_k: float

    def __post_init__(self) -> None:
        """Validate material properties and physically meaningful ranges."""
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must not be empty")

        positive_properties = {
            "youngs_modulus_pa": self.youngs_modulus_pa,
            "density_kg_m3": self.density_kg_m3,
            "thermal_conductivity_w_mk": self.thermal_conductivity_w_mk,
            "specific_heat_j_kgk": self.specific_heat_j_kgk,
        }
        for name, value in positive_properties.items():
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{name} must be finite and positive")

        if (
            isinstance(self.poissons_ratio, bool)
            or not isinstance(self.poissons_ratio, (int, float))
            or not isfinite(self.poissons_ratio)
            or not -1 < self.poissons_ratio < 0.5
        ):
            raise ValueError("poissons_ratio must be in the range (-1, 0.5)")

        if (
            isinstance(self.thermal_expansion_per_k, bool)
            or not isinstance(self.thermal_expansion_per_k, (int, float))
            or not isfinite(self.thermal_expansion_per_k)
            or self.thermal_expansion_per_k < 0
        ):
            raise ValueError(
                "thermal_expansion_per_k must be finite and non-negative"
            )
