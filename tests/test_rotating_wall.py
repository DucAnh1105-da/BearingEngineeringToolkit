import pytest

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    RotatingWallCaseConfig,
    prepare_rotating_wall_case,
    run_rotating_wall_sensitivity_study,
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


def make_config(model: LubricantTemperatureModel, **overrides):
    args = {
        "lubricant_model": model,
        "lubricant_temperature_k": 333.15,
        "inner_radius_m": 0.05,
        "radial_gap_m": 0.001,
        "axial_length_m": 0.1,
        "angular_velocity_rad_s": 100.0,
    }
    args.update(overrides)
    return RotatingWallCaseConfig(**args)


def test_rotating_wall_preparation_calculates_couette_estimates(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = prepare_rotating_wall_case(make_config(oil_model))
    assert result.rotor_surface_speed_m_s == pytest.approx(5.0)
    assert result.nominal_shear_rate_per_s == pytest.approx(5000.0)
    assert result.nominal_wall_shear_stress_pa == pytest.approx(
        result.dynamic_viscosity_pa_s * 5000.0
    )
    assert result.viscous_heat_flux_w_m2 == pytest.approx(
        result.nominal_wall_shear_stress_pa * 5.0
    )
    assert result.estimated_viscous_dissipation_w == pytest.approx(
        result.viscous_heat_flux_w_m2 * result.rotor_wetted_area_m2
    )


def test_viscous_torque_matches_shear_moment_and_power_balance(
    oil_model: LubricantTemperatureModel,
) -> None:
    config = make_config(oil_model)
    result = prepare_rotating_wall_case(config)
    expected_torque = (
        result.nominal_wall_shear_stress_pa
        * result.rotor_wetted_area_m2
        * config.inner_radius_m
    )
    assert result.estimated_viscous_torque_nm == pytest.approx(expected_torque)
    assert result.estimated_viscous_dissipation_w == pytest.approx(
        result.estimated_viscous_torque_nm * abs(config.angular_velocity_rad_s)
    )


def test_zero_rotation_gives_zero_shear_torque_and_dissipation(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = prepare_rotating_wall_case(
        make_config(oil_model, angular_velocity_rad_s=0.0)
    )
    assert result.rotor_surface_speed_m_s == 0.0
    assert result.nominal_wall_shear_stress_pa == 0.0
    assert result.estimated_viscous_torque_nm == 0.0
    assert result.estimated_viscous_dissipation_w == 0.0


def test_rotation_direction_is_preserved_but_estimates_use_magnitudes(
    oil_model: LubricantTemperatureModel,
) -> None:
    positive = prepare_rotating_wall_case(make_config(oil_model))
    negative = prepare_rotating_wall_case(
        make_config(oil_model, angular_velocity_rad_s=-100.0)
    )
    assert negative.angular_velocity_rad_s == -100.0
    assert negative.rotor_surface_speed_m_s == positive.rotor_surface_speed_m_s
    assert negative.estimated_viscous_torque_nm == positive.estimated_viscous_torque_nm
    assert negative.estimated_viscous_dissipation_w == positive.estimated_viscous_dissipation_w


def test_rotation_axis_is_normalized(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = prepare_rotating_wall_case(
        make_config(oil_model, rotation_axis=(0.0, 0.0, 2.0))
    )
    assert result.rotation_axis_unit_vector == (0.0, 0.0, 1.0)


@pytest.mark.parametrize(
    "overrides",
    [
        {"inner_radius_m": 0.0},
        {"radial_gap_m": -0.1},
        {"axial_length_m": float("inf")},
        {"angular_velocity_rad_s": float("nan")},
        {"rotation_axis": (0.0, 0.0, 0.0)},
        {"rotation_axis": (1.0, 2.0)},
        {"rotating_wall_zone_name": "wall", "stationary_wall_zone_name": "wall"},
        {"lubricant_temperature_k": 293.15},
    ],
)
def test_rejects_invalid_rotating_wall_case_inputs(
    oil_model: LubricantTemperatureModel,
    overrides: dict,
) -> None:
    with pytest.raises((TypeError, ValueError)):
        make_config(oil_model, **overrides)


def test_preparation_serializes_to_json_compatible_dict(
    oil_model: LubricantTemperatureModel,
) -> None:
    result = prepare_rotating_wall_case(make_config(oil_model))
    payload = result.to_dict()
    assert payload["rotating_wall_zone_name"] == "rotor-wall"
    assert payload["stationary_wall_zone_name"] == "housing-wall"
    assert "estimated_viscous_torque_nm" in payload
    assert "fluent_setup_requirements" in payload


def test_sensitivity_study_returns_full_cartesian_product(
    oil_model: LubricantTemperatureModel,
) -> None:
    points = run_rotating_wall_sensitivity_study(
        make_config(oil_model),
        radial_gaps_m=(0.0005, 0.001),
        angular_velocities_rad_s=(50.0, 100.0, 150.0),
        lubricant_temperatures_k=(323.15, 333.15),
    )
    assert len(points) == 12
    assert points[0].lubricant_temperature_k == 323.15
    assert points[0].radial_gap_m == 0.0005
    assert points[0].angular_velocity_rad_s == 50.0
    assert points[-1].lubricant_temperature_k == 333.15
    assert points[-1].radial_gap_m == 0.001
    assert points[-1].angular_velocity_rad_s == 150.0


def test_torque_scales_linearly_with_speed_and_inverse_gap(
    oil_model: LubricantTemperatureModel,
) -> None:
    points = run_rotating_wall_sensitivity_study(
        make_config(oil_model),
        radial_gaps_m=(0.0005, 0.001),
        angular_velocities_rad_s=(50.0, 100.0),
    )
    by_case = {
        (point.radial_gap_m, point.angular_velocity_rad_s): point
        for point in points
    }
    baseline = by_case[(0.001, 50.0)].estimated_viscous_torque_nm
    assert by_case[(0.001, 100.0)].estimated_viscous_torque_nm == pytest.approx(
        2.0 * baseline
    )
    assert by_case[(0.0005, 50.0)].estimated_viscous_torque_nm == pytest.approx(
        2.0 * baseline
    )
    assert by_case[(0.0005, 100.0)].estimated_viscous_torque_nm == pytest.approx(
        4.0 * baseline
    )


def test_sensitivity_study_uses_temperature_dependent_viscosity(
    oil_model: LubricantTemperatureModel,
) -> None:
    points = run_rotating_wall_sensitivity_study(
        make_config(oil_model),
        radial_gaps_m=(0.001,),
        angular_velocities_rad_s=(100.0,),
        lubricant_temperatures_k=(323.15, 373.15),
    )
    assert points[0].dynamic_viscosity_pa_s > points[1].dynamic_viscosity_pa_s
    assert points[0].estimated_viscous_torque_nm > points[1].estimated_viscous_torque_nm


@pytest.mark.parametrize(
    "kwargs",
    [
        {"radial_gaps_m": ()},
        {"radial_gaps_m": (0.0,)},
        {"radial_gaps_m": (float("nan"),)},
        {"angular_velocities_rad_s": ()},
        {"angular_velocities_rad_s": (float("inf"),)},
        {"lubricant_temperatures_k": ()},
        {"lubricant_temperatures_k": (293.15,)},
    ],
)
def test_sensitivity_study_rejects_invalid_sweep_values(
    oil_model: LubricantTemperatureModel,
    kwargs: dict,
) -> None:
    with pytest.raises(ValueError):
        run_rotating_wall_sensitivity_study(
            make_config(oil_model),
            radial_gaps_m=kwargs.get("radial_gaps_m", (0.001,)),
            angular_velocities_rad_s=kwargs.get(
                "angular_velocities_rad_s", (100.0,)
            ),
            lubricant_temperatures_k=kwargs.get("lubricant_temperatures_k"),
        )


def test_sensitivity_study_rejects_wrong_base_type() -> None:
    with pytest.raises(TypeError):
        run_rotating_wall_sensitivity_study(
            object(),
            radial_gaps_m=(0.001,),
            angular_velocities_rad_s=(100.0,),
        )
