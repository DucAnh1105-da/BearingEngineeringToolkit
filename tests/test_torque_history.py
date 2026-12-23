import pytest

from bearing_toolkit.cfd import assess_rotating_wall_torque_history


def test_stable_history_uses_final_window_and_magnitude() -> None:
    result = assess_rotating_wall_torque_history(
        (1, 2, 3, 4, 5), (-1.0, -2.0, -2.01, -1.99, -2.0),
        window_size=4, max_relative_range_percent=2.0,
    )
    assert result.stable
    assert result.first_iteration == 2
    assert result.last_iteration == 5
    assert result.mean_torque_nm == pytest.approx(2.0)
    assert result.relative_range_percent == pytest.approx(1.0)


def test_unsteady_history_fails_range_limit() -> None:
    result = assess_rotating_wall_torque_history(
        (1, 2, 3, 4), (1.0, 1.0, 1.0, 1.2),
        window_size=4, max_relative_range_percent=2.0,
    )
    assert not result.stable
    assert result.relative_range_percent > 2.0


def test_sign_reversal_fails_even_if_magnitudes_match() -> None:
    result = assess_rotating_wall_torque_history(
        (1, 2, 3), (1.0, -1.0, 1.0), window_size=3,
    )
    assert not result.stable
    assert not result.sign_consistent


def test_zero_torque_window_is_stable_only_when_constant() -> None:
    result = assess_rotating_wall_torque_history((1, 2), (0.0, 0.0))
    assert result.stable
    assert result.relative_range_percent is None


@pytest.mark.parametrize(
    ("iterations", "torques", "kwargs"),
    [
        ((1,), (1.0,), {}),
        ((1, 2), (1.0,), {}),
        ((1, 1), (1.0, 1.0), {}),
        ((2, 1), (1.0, 1.0), {}),
        ((-1, 1), (1.0, 1.0), {}),
        ((1, 2), (1.0, float("nan")), {}),
        ((1, 2), (1.0, 1.0), {"window_size": 1}),
        ((1, 2), (1.0, 1.0), {"window_size": 3}),
        ((1, 2), (1.0, 1.0), {"max_relative_range_percent": -1.0}),
    ],
)
def test_rejects_invalid_history_inputs(iterations, torques, kwargs) -> None:
    with pytest.raises((TypeError, ValueError)):
        assess_rotating_wall_torque_history(iterations, torques, **kwargs)


def test_history_assessment_serializes() -> None:
    result = assess_rotating_wall_torque_history((10, 20), (0.2, 0.201))
    data = result.to_dict()
    assert data["stable"]
    assert data["sample_count"] == 2
