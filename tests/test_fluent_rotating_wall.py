from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bearing_toolkit.cfd import (
    LubricantProperties,
    LubricantTemperatureModel,
    RotatingWallCaseConfig,
    prepare_rotating_wall_case,
)
from bearing_toolkit.simulation.rotating_wall import (
    configure_rotating_wall_boundaries,
)


class FakeWallCollection(dict):
    def get_object_names(self) -> list[str]:
        return list(self.keys())


def momentum_settings():
    return SimpleNamespace(
        wall_motion=SimpleNamespace(set_state=Mock()),
        relative=SimpleNamespace(set_state=Mock()),
        velocity_spec=SimpleNamespace(set_state=Mock()),
        rotation_speed=SimpleNamespace(value=SimpleNamespace(set_state=Mock())),
        rotation_axis_origin=SimpleNamespace(set_state=Mock()),
        rotation_axis_direction=SimpleNamespace(set_state=Mock()),
    )


@pytest.fixture
def preparation():
    oil = LubricantProperties("Oil", 860.0, 0.04, 1900.0, 0.13)
    model = LubricantTemperatureModel(
        base_properties=oil,
        low_temperature_c=40.0,
        low_kinematic_viscosity_cst=46.0,
        high_temperature_c=100.0,
        high_kinematic_viscosity_cst=6.8,
    )
    config = RotatingWallCaseConfig(
        lubricant_model=model,
        lubricant_temperature_k=333.15,
        inner_radius_m=0.05,
        radial_gap_m=0.001,
        axial_length_m=0.1,
        angular_velocity_rad_s=100.0,
        rotation_axis=(0.0, 0.0, 2.0),
    )
    return prepare_rotating_wall_case(config)


def fake_session():
    rotor = SimpleNamespace(momentum=momentum_settings())
    housing = SimpleNamespace(
        momentum=SimpleNamespace(
            wall_motion=SimpleNamespace(set_state=Mock())
        )
    )
    walls = FakeWallCollection(
        **{"rotor-wall": rotor, "housing-wall": housing}
    )
    client = SimpleNamespace(
        settings=SimpleNamespace(
            setup=SimpleNamespace(
                boundary_conditions=SimpleNamespace(wall=walls)
            )
        )
    )
    return SimpleNamespace(client=client), rotor, housing


def test_configures_rotating_and_stationary_walls(preparation) -> None:
    session, rotor, housing = fake_session()
    result = configure_rotating_wall_boundaries(session, preparation)

    rotor.momentum.wall_motion.set_state.assert_called_once_with("Moving Wall")
    rotor.momentum.relative.set_state.assert_called_once_with(False)
    rotor.momentum.velocity_spec.set_state.assert_called_once_with("Rotational")
    rotor.momentum.rotation_speed.value.set_state.assert_called_once_with(100.0)
    rotor.momentum.rotation_axis_origin.set_state.assert_called_once_with([0.0, 0.0, 0.0])
    rotor.momentum.rotation_axis_direction.set_state.assert_called_once_with([0.0, 0.0, 1.0])
    housing.momentum.wall_motion.set_state.assert_called_once_with("Stationary Wall")
    assert result.relative_to_adjacent_cell_zone is False
    assert result.velocity_specification == "Rotational"


def test_missing_wall_zone_fails_before_any_boundary_change(preparation) -> None:
    session, rotor, housing = fake_session()
    session.client.settings.setup.boundary_conditions.wall.pop("housing-wall")

    with pytest.raises(ValueError, match="Required Fluent wall zones are missing"):
        configure_rotating_wall_boundaries(session, preparation)

    rotor.momentum.wall_motion.set_state.assert_not_called()
    housing.momentum.wall_motion.set_state.assert_not_called()


def test_rejects_wrong_preparation_type() -> None:
    session, _, _ = fake_session()
    with pytest.raises(TypeError, match="RotatingWallPreparation"):
        configure_rotating_wall_boundaries(session, None)
