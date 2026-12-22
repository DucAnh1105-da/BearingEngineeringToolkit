import pytest

from bearing_toolkit.cfd import LubricantProperties
from bearing_toolkit.cfd.benchmark import run_laminar_pipe_parametric_study


@pytest.fixture
def oil() -> LubricantProperties:
    return LubricantProperties(
        name="Benchmark oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )


def test_creates_cartesian_product_of_inputs(oil: LubricantProperties) -> None:
    result = run_laminar_pipe_parametric_study(
        oil, [0.008, 0.01], [0.3, 0.5], [1.0e-6, 2.0e-6]
    )
    assert len(result.points) == 8
    assert all(point.regime == "laminar" for point in result.points)
    assert result.assumptions


def test_pressure_drop_scales_linearly_with_length(oil: LubricantProperties) -> None:
    result = run_laminar_pipe_parametric_study(
        oil, [0.01], [0.25, 0.5], [1.0e-6]
    )
    assert result.points[1].pressure_drop_pa == pytest.approx(
        2.0 * result.points[0].pressure_drop_pa
    )


def test_pressure_drop_scales_linearly_with_flow_rate(oil: LubricantProperties) -> None:
    result = run_laminar_pipe_parametric_study(
        oil, [0.01], [0.5], [1.0e-6, 2.0e-6]
    )
    assert result.points[1].pressure_drop_pa == pytest.approx(
        2.0 * result.points[0].pressure_drop_pa
    )


def test_pressure_drop_has_inverse_fourth_power_diameter_scaling(
    oil: LubricantProperties,
) -> None:
    result = run_laminar_pipe_parametric_study(
        oil, [0.01, 0.02], [0.5], [1.0e-6]
    )
    assert result.points[1].pressure_drop_pa == pytest.approx(
        result.points[0].pressure_drop_pa / 16.0
    )


def test_non_laminar_points_are_retained_without_invalid_pressure_loss(
    oil: LubricantProperties,
) -> None:
    result = run_laminar_pipe_parametric_study(
        oil, [0.001], [0.5], [1.0e-4]
    )
    point = result.points[0]
    assert point.regime == "outside_laminar_range"
    assert point.reynolds_number >= result.transition_reynolds_number
    assert point.pressure_drop_pa is None
    assert point.wall_shear_stress_pa is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"diameters_m": [], "lengths_m": [0.5], "volumetric_flow_rates_m3_s": [1e-6]},
        {"diameters_m": [0.01], "lengths_m": [], "volumetric_flow_rates_m3_s": [1e-6]},
        {"diameters_m": [0.01], "lengths_m": [0.5], "volumetric_flow_rates_m3_s": []},
        {"diameters_m": [0.0], "lengths_m": [0.5], "volumetric_flow_rates_m3_s": [1e-6]},
        {"diameters_m": [0.01], "lengths_m": [float("nan")], "volumetric_flow_rates_m3_s": [1e-6]},
    ],
)
def test_rejects_invalid_sweep_inputs(
    oil: LubricantProperties, kwargs: dict[str, list[float]]
) -> None:
    with pytest.raises(ValueError):
        run_laminar_pipe_parametric_study(oil, **kwargs)


def test_rejects_invalid_transition_threshold(oil: LubricantProperties) -> None:
    with pytest.raises(ValueError, match="transition_reynolds_number"):
        run_laminar_pipe_parametric_study(
            oil, [0.01], [0.5], [1.0e-6], transition_reynolds_number=0.0
        )
