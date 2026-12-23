# SPDX-License-Identifier: Apache-2.0
"""Hertzian point-contact model for a sphere contacting a flat surface.

This is an idealized sphere-on-flat model. It is not an elliptical ball-raceway
model and must not be used as a direct substitute for bearing groove geometry.
"""

from dataclasses import dataclass
from math import isfinite, pi

from bearing_toolkit.core.material import Material


@dataclass(frozen=True, slots=True)
class HertzContactResult:
    """Results for an idealized, frictionless elastic sphere-on-flat contact."""

    normal_load_n: float
    sphere_radius_m: float
    equivalent_modulus_pa: float
    contact_radius_m: float
    contact_area_m2: float
    maximum_pressure_pa: float
    approach_m: float


def calculate_equivalent_modulus(
    first_material: Material,
    second_material: Material,
) -> float:
    """Return the combined elastic modulus for two isotropic materials.

    1/E* = (1 - nu1**2)/E1 + (1 - nu2**2)/E2
    """
    compliance = (
        (1.0 - first_material.poissons_ratio**2)
        / first_material.youngs_modulus_pa
        + (1.0 - second_material.poissons_ratio**2)
        / second_material.youngs_modulus_pa
    )
    return 1.0 / compliance


def calculate_sphere_on_flat_contact(
    normal_load_n: float,
    sphere_radius_m: float,
    sphere_material: Material,
    flat_material: Material,
) -> HertzContactResult:
    """Calculate Hertz contact quantities for a sphere on an elastic half-space.

    Assumptions
    -----------
    - Linear-elastic, homogeneous, isotropic materials.
    - Smooth, frictionless, non-conforming contact.
    - Small deformation and a contact patch small relative to sphere radius.
    - Quasi-static normal loading; no plasticity or residual stress.

    The model uses R* = R for a sphere against a flat surface.
    """
    if (
        isinstance(normal_load_n, bool)
        or not isinstance(normal_load_n, (int, float))
        or not isfinite(normal_load_n)
        or normal_load_n <= 0.0
    ):
        raise ValueError("normal_load_n must be a finite positive value")
    if (
        isinstance(sphere_radius_m, bool)
        or not isinstance(sphere_radius_m, (int, float))
        or not isfinite(sphere_radius_m)
        or sphere_radius_m <= 0.0
    ):
        raise ValueError("sphere_radius_m must be a finite positive value")
    if not isinstance(sphere_material, Material):
        raise TypeError("sphere_material must be a Material instance")
    if not isinstance(flat_material, Material):
        raise TypeError("flat_material must be a Material instance")

    equivalent_modulus = calculate_equivalent_modulus(
        sphere_material,
        flat_material,
    )
    contact_radius = (
        3.0 * normal_load_n * sphere_radius_m / (4.0 * equivalent_modulus)
    ) ** (1.0 / 3.0)
    contact_area = pi * contact_radius**2
    maximum_pressure = 3.0 * normal_load_n / (2.0 * pi * contact_radius**2)
    approach = contact_radius**2 / sphere_radius_m

    return HertzContactResult(
        normal_load_n=float(normal_load_n),
        sphere_radius_m=float(sphere_radius_m),
        equivalent_modulus_pa=equivalent_modulus,
        contact_radius_m=contact_radius,
        contact_area_m2=contact_area,
        maximum_pressure_pa=maximum_pressure,
        approach_m=approach,
    )
