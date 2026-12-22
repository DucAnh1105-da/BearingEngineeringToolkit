import math

import pytest

from bearing_toolkit.cfd import (
    CircularOilFeedPassage,
    LubricantProperties,
    calculate_laminar_pressure_drop,
)


@pytest.fixture
def lubricant() -> LubricantProperties:
    return LubricantProperties(
        "Synthetic reference oil",
        860.0,
        0.046,
        1900.0,
        0.13,
    )


@pytest.fixture
def passage() -> CircularOilFeedPassage:
    return CircularOilFeedPassage(diameter_m=0.01, length_m=0.5)


def test_hagen_poiseuille_pressure_drop(
    lubricant: LubricantProperties, passage: CircularOilFeedPassage
) -> None:
    flow_rate = 1.0e-6
    result = calculate_laminar_pressure_drop(lubricant, passage, flow_rate)
    expected = (
        128.0
        * lubricant.dynamic_viscosity_pa_s
        * passage.length_m
        * flow_rate
        / (math.pi * passage.diameter_m**4)
    )
    assert result.pressure_drop_pa == pytest.approx(expected)
    assert result.reynolds_number < 2300.0
    assert result.mean_velocity_m_s > 0.0
    assert result.wall_shear_stress_pa == pytest.approx(
        expected * passage.diameter_m / (4.0 * passage.length_m)
    )


def test_zero_flow_has_zero_pressure_drop(
    lubricant: LubricantProperties, passage: CircularOilFeedPassage
) -> None:
    result = calculate_laminar_pressure_drop(lubricant, passage, 0.0)
    assert result.pressure_drop_pa == 0.0
    assert result.reynolds_number == 0.0
    assert result.mean_velocity_m_s == 0.0
    assert result.wall_shear_stress_pa == 0.0


def test_model_rejects_flow_outside_laminar_range(
    lubricant: LubricantProperties, passage: CircularOilFeedPassage
) -> None:
    area = math.pi * passage.diameter_m**2 / 4.0
    critical_velocity = 2300.0 * lubricant.dynamic_viscosity_pa_s / (
        lubricant.density_kg_m3 * passage.diameter_m
    )
    flow_rate = area * critical_velocity
    with pytest.raises(ValueError, match="requires Reynolds number below"):
        calculate_laminar_pressure_drop(lubricant, passage, flow_rate)


@pytest.mark.parametrize("diameter,length", [(0.0, 1.0), (0.01, 0.0), (-1.0, 1.0)])
def test_passage_rejects_invalid_dimensions(diameter: float, length: float) -> None:
    with pytest.raises(ValueError):
        CircularOilFeedPassage(diameter, length)


@pytest.mark.parametrize("flow_rate", [-1.0, math.inf, math.nan, True])
def test_invalid_flow_rate_is_rejected(
    lubricant: LubricantProperties,
    passage: CircularOilFeedPassage,
    flow_rate: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_laminar_pressure_drop(lubricant, passage, flow_rate)


def test_invalid_transition_threshold_is_rejected(
    lubricant: LubricantProperties, passage: CircularOilFeedPassage
) -> None:
    with pytest.raises(ValueError):
        calculate_laminar_pressure_drop(
            lubricant, passage, 1.0e-6, transition_reynolds_number=0.0
        )


def test_wrong_models_are_rejected(passage: CircularOilFeedPassage) -> None:
    with pytest.raises(TypeError):
        calculate_laminar_pressure_drop(
            None, passage, 1.0e-6  # type: ignore[arg-type]
        )
    with pytest.raises(TypeError):
        calculate_laminar_pressure_drop(
            LubricantProperties("Oil", 850.0, 0.04, 1900.0, 0.13),
            None,
            1.0e-6,  # type: ignore[arg-type]
        )
