import pytest

from bearing_toolkit.thermal.steady_state import (
    calculate_cylindrical_wall_heat_transfer,
)


def reference_case():
    return calculate_cylindrical_wall_heat_transfer(
        inner_radius_m=0.020,
        outer_radius_m=0.030,
        length_m=0.100,
        thermal_conductivity_w_mk=45.0,
        inner_convection_coefficient_w_m2k=100.0,
        outer_convection_coefficient_w_m2k=20.0,
        inner_fluid_temperature_k=350.0,
        outer_fluid_temperature_k=300.0,
    )


def test_cylindrical_wall_reference_case() -> None:
    result = reference_case()
    assert result.total_resistance_k_w == pytest.approx(3.462697495)
    assert result.heat_transfer_w == pytest.approx(14.43960960)
    assert result.inner_wall_surface_temperature_k == pytest.approx(338.5093238)
    assert result.outer_wall_surface_temperature_k == pytest.approx(338.3022541)


def test_thermal_resistances_sum_to_total() -> None:
    result = reference_case()
    assert result.total_resistance_k_w == pytest.approx(
        result.inner_convection_resistance_k_w
        + result.wall_conduction_resistance_k_w
        + result.outer_convection_resistance_k_w
    )


def test_heat_flow_reverses_when_temperature_difference_reverses() -> None:
    forward = reference_case()
    reverse = calculate_cylindrical_wall_heat_transfer(
        0.020, 0.030, 0.100, 45.0, 100.0, 20.0, 300.0, 350.0
    )
    assert reverse.heat_transfer_w == pytest.approx(-forward.heat_transfer_w)


def test_equal_fluid_temperatures_produce_zero_heat_flow() -> None:
    result = calculate_cylindrical_wall_heat_transfer(
        0.020, 0.030, 0.100, 45.0, 100.0, 20.0, 320.0, 320.0
    )
    assert result.heat_transfer_w == pytest.approx(0.0)
    assert result.inner_wall_surface_temperature_k == pytest.approx(320.0)
    assert result.outer_wall_surface_temperature_k == pytest.approx(320.0)


def test_invalid_radius_order_is_rejected() -> None:
    with pytest.raises(ValueError, match="outer_radius_m"):
        calculate_cylindrical_wall_heat_transfer(
            0.03, 0.02, 0.1, 45.0, 100.0, 20.0, 350.0, 300.0
        )


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf"), True])
def test_invalid_positive_inputs_are_rejected(value: float) -> None:
    with pytest.raises(ValueError):
        calculate_cylindrical_wall_heat_transfer(
            value, 0.03, 0.1, 45.0, 100.0, 20.0, 350.0, 300.0
        )
