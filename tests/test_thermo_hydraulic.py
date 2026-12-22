import pytest

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    calculate_thermo_hydraulic_pipe_state,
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


def solve(model: LubricantTemperatureModel, **overrides: float):
    args = {
        "lubricant_model": model,
        "inlet_temperature_k": 333.15,
        "ambient_temperature_k": 313.15,
        "volumetric_flow_rate_m3_s": 1.0e-6,
        "inner_diameter_m": 0.01,
        "length_m": 0.5,
        "wall_outer_diameter_m": 0.012,
        "wall_thermal_conductivity_w_mk": 16.0,
        "outer_convection_coefficient_w_m2k": 25.0,
    }
    args.update(overrides)
    return calculate_thermo_hydraulic_pipe_state(**args)


def test_thermal_hydraulic_state_converges_and_closes_energy_balance(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = solve(oil_model)
    assert result.converged
    assert result.iterations <= 100
    assert result.ambient_temperature_k < result.outlet_temperature_k < result.inlet_temperature_k
    assert result.pressure_drop_pa > 0.0
    assert result.heat_transfer_w > 0.0
    assert abs(result.energy_balance_residual_w) < 0.01


def test_insulated_limit_preserves_inlet_temperature(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = solve(
        oil_model,
        outer_convection_coefficient_w_m2k=1.0e-6,
    )
    assert result.outlet_temperature_k == pytest.approx(333.15, abs=1.0e-5)
    assert abs(result.heat_transfer_w) < 1.0e-4


def test_equal_inlet_and_ambient_temperatures_give_zero_heat_transfer(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = solve(
        oil_model,
        inlet_temperature_k=313.15,
        ambient_temperature_k=313.15,
    )
    assert result.outlet_temperature_k == pytest.approx(313.15)
    assert result.heat_transfer_w == pytest.approx(0.0, abs=1.0e-10)


def test_higher_external_convection_moves_outlet_toward_ambient(
    oil_model: LubricantTemperatureModel,
) -> None:
    weak = solve(oil_model, outer_convection_coefficient_w_m2k=5.0)
    strong = solve(oil_model, outer_convection_coefficient_w_m2k=100.0)
    assert strong.outlet_temperature_k < weak.outlet_temperature_k


def test_rejects_non_laminar_operating_point(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="outside the configured laminar range"):
        solve(oil_model, volumetric_flow_rate_m3_s=1.0e-4)


def test_rejects_invalid_wall_geometry(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="must exceed"):
        solve(oil_model, wall_outer_diameter_m=0.01)


def test_rejects_invalid_iteration_count(
    oil_model: LubricantTemperatureModel,
) -> None:
    with pytest.raises(ValueError, match="max_iterations"):
        solve(oil_model, max_iterations=0)


def test_reports_iteration_limit_without_claiming_convergence(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = solve(
        oil_model,
        max_iterations=1,
        temperature_tolerance_k=1.0e-14,
    )
    assert result.iterations == 1
    assert not result.converged
