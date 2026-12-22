import math

import pytest

from bearing_toolkit.cfd import LubricantProperties
from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel


@pytest.fixture
def model() -> LubricantTemperatureModel:
    base = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.04,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    return LubricantTemperatureModel(
        base_properties=base,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
        density_reference_temperature_c=40.0,
        volumetric_expansion_coefficient_per_k=0.0007,
    )


def test_model_reproduces_both_reference_viscosities(
    model: LubricantTemperatureModel,
) -> None:
    assert model.evaluate(40.0).kinematic_viscosity_cst == pytest.approx(46.0)
    assert model.evaluate(100.0).kinematic_viscosity_cst == pytest.approx(6.8)


def test_viscosity_decreases_as_temperature_increases(
    model: LubricantTemperatureModel,
) -> None:
    cold = model.evaluate(40.0)
    warm = model.evaluate(60.0)
    hot = model.evaluate(100.0)
    assert cold.dynamic_viscosity_pa_s > warm.dynamic_viscosity_pa_s > hot.dynamic_viscosity_pa_s


def test_density_decreases_with_temperature(model: LubricantTemperatureModel) -> None:
    cold = model.evaluate(40.0)
    hot = model.evaluate(100.0)
    assert cold.density_kg_m3 == pytest.approx(860.0)
    assert hot.density_kg_m3 < cold.density_kg_m3


def test_can_create_existing_lubricant_model_at_temperature(
    model: LubricantTemperatureModel,
) -> None:
    properties = model.lubricant_properties_at(60.0)
    state = model.evaluate(60.0)
    assert properties.dynamic_viscosity_pa_s == pytest.approx(state.dynamic_viscosity_pa_s)
    assert properties.density_kg_m3 == pytest.approx(state.density_kg_m3)
    assert properties.specific_heat_j_kgk == pytest.approx(1900.0)
    assert properties.thermal_conductivity_w_mk == pytest.approx(0.13)


@pytest.mark.parametrize("temperature", [39.99, 100.01, math.inf, math.nan, True])
def test_rejects_temperature_outside_range_or_invalid(
    model: LubricantTemperatureModel, temperature: float
) -> None:
    with pytest.raises(ValueError):
        model.evaluate(temperature)


def test_rejects_reversed_temperature_range() -> None:
    base = LubricantProperties("Oil", 860.0, 0.04, 1900.0, 0.13)
    with pytest.raises(ValueError, match="low_temperature_c"):
        LubricantTemperatureModel(base, 100.0, 6.8, 40.0, 46.0)


def test_rejects_viscosity_increasing_with_temperature() -> None:
    base = LubricantProperties("Oil", 860.0, 0.04, 1900.0, 0.13)
    with pytest.raises(ValueError, match="must exceed"):
        LubricantTemperatureModel(base, 40.0, 6.8, 100.0, 46.0)


def test_rejects_non_positive_density_expansion_denominator() -> None:
    base = LubricantProperties("Oil", 860.0, 0.04, 1900.0, 0.13)
    with pytest.raises(ValueError, match="density correction"):
        LubricantTemperatureModel(
            base, 40.0, 46.0, 100.0, 6.8,
            density_reference_temperature_c=100000.0,
            volumetric_expansion_coefficient_per_k=1.0,
        )
