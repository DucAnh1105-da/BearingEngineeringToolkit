import pytest

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    run_laminar_pipe_parametric_study,
)


def test_temperature_changes_reynolds_and_laminar_pressure_drop() -> None:
    base = LubricantProperties("Reference oil", 860.0, 0.04, 1900.0, 0.13)
    model = LubricantTemperatureModel(
        base_properties=base,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
    )
    common = {
        "diameters_m": [0.01],
        "lengths_m": [0.5],
        "volumetric_flow_rates_m3_s": [1.0e-6],
    }
    cold = run_laminar_pipe_parametric_study(
        model.lubricant_properties_at(40.0), **common
    ).points[0]
    hot = run_laminar_pipe_parametric_study(
        model.lubricant_properties_at(100.0), **common
    ).points[0]

    assert cold.regime == hot.regime == "laminar"
    assert cold.reynolds_number < hot.reynolds_number
    assert cold.pressure_drop_pa > hot.pressure_drop_pa
    assert cold.pressure_drop_pa / hot.pressure_drop_pa == pytest.approx(
        model.evaluate(40.0).dynamic_viscosity_pa_s
        / model.evaluate(100.0).dynamic_viscosity_pa_s
    )
