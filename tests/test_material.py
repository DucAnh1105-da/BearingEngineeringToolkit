import pytest

from bearing_toolkit.core.material import Material


@pytest.fixture
def valid_material() -> Material:
    # Synthetic reference values for software tests, not design allowables.
    return Material(
        "Synthetic steel",
        210e9,
        0.30,
        7850.0,
        46.0,
        460.0,
        12e-6,
    )


def test_valid_material_properties(valid_material: Material) -> None:
    assert valid_material.youngs_modulus_pa == pytest.approx(210e9)
    assert valid_material.poissons_ratio == pytest.approx(0.30)


@pytest.mark.parametrize(
    "field,value",
    [
        ("youngs_modulus_pa", 0.0),
        ("density_kg_m3", -1.0),
        ("thermal_conductivity_w_mk", float("nan")),
        ("specific_heat_j_kgk", float("inf")),
    ],
)
def test_invalid_positive_properties_are_rejected(
    valid_material: Material, field: str, value: float
) -> None:
    values = {
        name: getattr(valid_material, name)
        for name in valid_material.__dataclass_fields__
    }
    values[field] = value
    with pytest.raises(ValueError):
        Material(**values)


@pytest.mark.parametrize("value", [-1.0, 0.5, float("nan")])
def test_invalid_poissons_ratio_is_rejected(
    valid_material: Material, value: float
) -> None:
    values = {
        name: getattr(valid_material, name)
        for name in valid_material.__dataclass_fields__
    }
    values["poissons_ratio"] = value
    with pytest.raises(ValueError):
        Material(**values)


def test_boolean_material_property_is_rejected() -> None:
    with pytest.raises(ValueError):
        Material("Invalid", True, 0.3, 7800.0, 45.0, 460.0, 12e-6)
