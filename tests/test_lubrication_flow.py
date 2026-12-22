import math

import pytest

from bearing_toolkit.cfd import (
    FlowPassage,
    LubricantProperties,
    calculate_internal_flow,
)


@pytest.fixture
def lubricant() -> LubricantProperties:
    return LubricantProperties(
        name="Synthetic ISO VG reference oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )


@pytest.fixture
def circular_passage() -> FlowPassage:
    diameter = 0.01
    return FlowPassage(
        cross_section_area_m2=math.pi * diameter**2 / 4.0,
        wetted_perimeter_m=math.pi * diameter,
    )


def test_hydraulic_diameter_of_circular_passage(circular_passage: FlowPassage) -> None:
    assert circular_passage.hydraulic_diameter_m == pytest.approx(0.01)


def test_internal_flow_calculation(
    lubricant: LubricantProperties, circular_passage: FlowPassage
) -> None:
    flow_rate = 1.0e-5
    result = calculate_internal_flow(lubricant, circular_passage, flow_rate)
    expected_velocity = flow_rate / circular_passage.cross_section_area_m2
    expected_reynolds = (
        lubricant.density_kg_m3
        * expected_velocity
        * 0.01
        / lubricant.dynamic_viscosity_pa_s
    )
    assert result.mean_velocity_m_s == pytest.approx(expected_velocity)
    assert result.hydraulic_diameter_m == pytest.approx(0.01)
    assert result.reynolds_number == pytest.approx(expected_reynolds)
    assert result.mass_flow_rate_kg_s == pytest.approx(860.0 * flow_rate)


def test_zero_flow_returns_zero_velocity_reynolds_and_mass_flow(
    lubricant: LubricantProperties, circular_passage: FlowPassage
) -> None:
    result = calculate_internal_flow(lubricant, circular_passage, 0.0)
    assert result.mean_velocity_m_s == 0.0
    assert result.reynolds_number == 0.0
    assert result.mass_flow_rate_kg_s == 0.0


@pytest.mark.parametrize("value", [0.0, -1.0, math.inf, math.nan, True])
def test_lubricant_properties_reject_invalid_values(value: float) -> None:
    with pytest.raises(ValueError):
        LubricantProperties("Oil", value, 0.04, 1900.0, 0.13)


@pytest.mark.parametrize("area,perimeter", [(0.0, 1.0), (1.0, 0.0), (-1.0, 1.0)])
def test_passage_rejects_non_positive_geometry(area: float, perimeter: float) -> None:
    with pytest.raises(ValueError):
        FlowPassage(area, perimeter)


@pytest.mark.parametrize("flow_rate", [-1.0, math.inf, math.nan, True])
def test_flow_rate_must_be_finite_and_non_negative(
    lubricant: LubricantProperties,
    circular_passage: FlowPassage,
    flow_rate: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_internal_flow(lubricant, circular_passage, flow_rate)


def test_wrong_input_models_are_rejected() -> None:
    with pytest.raises(TypeError):
        calculate_internal_flow(
            None, FlowPassage(1.0, 1.0), 1.0  # type: ignore[arg-type]
        )
    with pytest.raises(TypeError):
        calculate_internal_flow(
            LubricantProperties("Oil", 850.0, 0.04, 1900.0, 0.13),
            None,
            1.0,  # type: ignore[arg-type]
        )
