import pytest

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    simulate_lubricant_transient_temperature,
)


@pytest.fixture
def oil_model() -> LubricantTemperatureModel:
    return LubricantTemperatureModel(
        base_properties=LubricantProperties(
            name="Reference oil",
            density_kg_m3=860.0,
            dynamic_viscosity_pa_s=0.04,
            specific_heat_j_kgk=1900.0,
            thermal_conductivity_w_mk=0.13,
        ),
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
    )


def simulate(model: LubricantTemperatureModel, **overrides: float):
    args = {
        "lubricant_model": model,
        "initial_temperature_k": 333.15,
        "ambient_temperature_k": 313.15,
        "oil_mass_kg": 0.5,
        "heat_input_w": 15.0,
        "thermal_conductance_w_k": 0.8,
        "duration_s": 120.0,
        "time_step_s": 2.0,
    }
    args.update(overrides)
    return simulate_lubricant_transient_temperature(**args)


def test_heating_history_increases_temperature_and_reduces_viscosity(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = simulate(oil_model)
    assert len(result.points) == 61
    assert result.points[-1].temperature_k > result.points[0].temperature_k
    assert (
        result.points[-1].dynamic_viscosity_pa_s
        < result.points[0].dynamic_viscosity_pa_s
    )
    assert result.points[-1].time_s == pytest.approx(120.0)


def test_zero_conductance_matches_linear_energy_balance(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = simulate(
        oil_model,
        thermal_conductance_w_k=0.0,
        heat_input_w=10.0,
    )
    expected = 333.15 + 10.0 * 120.0 / (0.5 * 1900.0)
    assert result.points[-1].temperature_k == pytest.approx(expected)


def test_zero_heat_input_relaxes_toward_ambient(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = simulate(oil_model, heat_input_w=0.0)
    assert 313.15 < result.points[-1].temperature_k < 333.15


def test_duration_remainder_is_included(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = simulate(oil_model, duration_s=5.5, time_step_s=2.0)
    assert result.points[-1].time_s == pytest.approx(5.5)


def test_rejects_temperature_outside_viscosity_data_range(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="left lubricant viscosity data range"):
        simulate(oil_model, heat_input_w=1000.0, thermal_conductance_w_k=0.0)


def test_rejects_invalid_thermal_conductance(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="must be non-negative"):
        simulate(oil_model, thermal_conductance_w_k=-1.0)


def test_rejects_duration_shorter_than_time_step(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="at least one time_step_s"):
        simulate(oil_model, duration_s=1.0, time_step_s=2.0)
