import math

import pytest

from bearing_toolkit.calculations.hertz import (
    calculate_equivalent_modulus,
    calculate_sphere_on_flat_contact,
)
from bearing_toolkit.core.material import Material


@pytest.fixture
def steel() -> Material:
    # Idealized isotropic reference material for equation verification only.
    return Material("Reference steel", 210e9, 0.30, 7850.0, 46.0, 460.0, 12e-6)


def test_equivalent_modulus_for_identical_materials(steel: Material) -> None:
    expected = 210e9 / (2.0 * (1.0 - 0.30**2))
    assert calculate_equivalent_modulus(steel, steel) == pytest.approx(expected)


def test_sphere_on_flat_reference_case(steel: Material) -> None:
    result = calculate_sphere_on_flat_contact(1000.0, 0.01, steel, steel)
    assert result.equivalent_modulus_pa == pytest.approx(115.3846153846e9, rel=1e-10)
    assert result.contact_radius_m == pytest.approx(0.0004020725759, rel=1e-8)
    assert result.maximum_pressure_pa == pytest.approx(2.953469443e9, rel=1e-8)
    assert result.approach_m == pytest.approx(1.616623563e-5, rel=1e-8)
    assert result.contact_area_m2 == pytest.approx(math.pi * result.contact_radius_m**2)


def test_contact_result_is_symmetric_in_material_order(steel: Material) -> None:
    softer = Material("Reference polymer", 3e9, 0.38, 1200.0, 0.2, 1500.0, 60e-6)
    forward = calculate_sphere_on_flat_contact(500.0, 0.008, steel, softer)
    reverse = calculate_sphere_on_flat_contact(500.0, 0.008, softer, steel)
    assert forward.contact_radius_m == pytest.approx(reverse.contact_radius_m)
    assert forward.maximum_pressure_pa == pytest.approx(reverse.maximum_pressure_pa)


@pytest.mark.parametrize("load", [0.0, -1.0, float("nan"), float("inf"), True])
def test_invalid_normal_load_is_rejected(steel: Material, load: float) -> None:
    with pytest.raises(ValueError):
        calculate_sphere_on_flat_contact(load, 0.01, steel, steel)


@pytest.mark.parametrize("radius", [0.0, -0.01, float("nan"), float("inf"), True])
def test_invalid_sphere_radius_is_rejected(steel: Material, radius: float) -> None:
    with pytest.raises(ValueError):
        calculate_sphere_on_flat_contact(100.0, radius, steel, steel)
