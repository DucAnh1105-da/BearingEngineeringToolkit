import pytest

from bearing_toolkit.simulation.mesh_independence import (
    MeshStudyPoint,
    assess_mesh_independence,
)


@pytest.fixture
def study_points() -> tuple[MeshStudyPoint, ...]:
    # A synthetic, monotonic, second-order-like sequence with r = 2.
    return (
        MeshStudyPoint("coarse", 1000, 110.0),
        MeshStudyPoint("medium", 8000, 102.5),
        MeshStudyPoint("fine", 64000, 100.625),
    )


def test_three_grid_study_estimates_second_order_convergence(
    study_points: tuple[MeshStudyPoint, ...],
) -> None:
    report = assess_mesh_independence(study_points)
    assert report.apparent_order == pytest.approx(2.0)
    assert report.coarse_to_medium_refinement_ratio == pytest.approx(2.0)
    assert report.medium_to_fine_refinement_ratio == pytest.approx(2.0)
    assert report.richardson_extrapolated_pressure_drop_pa == pytest.approx(100.0)
    assert report.fine_grid_gci_percent > 0.0
    assert report.asymptotic_range_indicator == pytest.approx(1.0, abs=0.03)


def test_input_order_does_not_change_result(
    study_points: tuple[MeshStudyPoint, ...],
) -> None:
    forward = assess_mesh_independence(study_points)
    reverse = assess_mesh_independence(tuple(reversed(study_points)))
    assert reverse == forward


def test_uses_measured_characteristic_cell_size_when_available() -> None:
    points = (
        MeshStudyPoint("coarse", 1000, 110.0, characteristic_cell_size_m=0.008),
        MeshStudyPoint("medium", 8000, 102.5, characteristic_cell_size_m=0.004),
        MeshStudyPoint("fine", 64000, 100.625, characteristic_cell_size_m=0.002),
    )

    report = assess_mesh_independence(points)

    assert report.coarse_to_medium_refinement_ratio == pytest.approx(2.0)
    assert report.medium_to_fine_refinement_ratio == pytest.approx(2.0)
    assert report.asymptotic_range_satisfied


def test_rejects_partial_characteristic_cell_sizes() -> None:
    points = (
        MeshStudyPoint("coarse", 1000, 110.0, characteristic_cell_size_m=0.008),
        MeshStudyPoint("medium", 8000, 102.5),
        MeshStudyPoint("fine", 64000, 100.625),
    )

    with pytest.raises(ValueError, match="provided for all three"):
        assess_mesh_independence(points)


def test_requires_exactly_three_grids(study_points: tuple[MeshStudyPoint, ...]) -> None:
    with pytest.raises(ValueError, match="exactly three"):
        assess_mesh_independence(study_points[:2])


def test_rejects_non_monotonic_convergence() -> None:
    points = (
        MeshStudyPoint("coarse", 1000, 100.0),
        MeshStudyPoint("medium", 8000, 102.0),
        MeshStudyPoint("fine", 64000, 101.0),
    )
    with pytest.raises(ValueError, match="monotonically"):
        assess_mesh_independence(points)


def test_rejects_inconsistent_refinement_ratios() -> None:
    points = (
        MeshStudyPoint("coarse", 1000, 110.0),
        MeshStudyPoint("medium", 4000, 103.0),
        MeshStudyPoint("fine", 64000, 100.5),
    )
    with pytest.raises(ValueError, match="systematic"):
        assess_mesh_independence(points)


@pytest.mark.parametrize("count", [0, -1, True, 1.5])
def test_rejects_invalid_cell_count(count: int) -> None:
    with pytest.raises(ValueError):
        MeshStudyPoint("bad", count, 10.0)


@pytest.mark.parametrize("pressure", [0.0, -1.0, float("inf"), float("nan"), True])
def test_rejects_invalid_pressure(pressure: float) -> None:
    with pytest.raises(ValueError):
        MeshStudyPoint("bad", 100, pressure)


def test_rejects_invalid_safety_factor(
    study_points: tuple[MeshStudyPoint, ...],
) -> None:
    with pytest.raises(ValueError, match="safety_factor"):
        assess_mesh_independence(study_points, safety_factor=0.0)


def test_reports_when_gci_sequence_is_outside_asymptotic_range() -> None:
    points = (
        MeshStudyPoint("coarse", 1000, 110.0),
        MeshStudyPoint("medium", 8000, 102.5),
        MeshStudyPoint("fine", 64000, 100.625),
    )

    report = assess_mesh_independence(points, asymptotic_range_tolerance=0.001)

    assert not report.asymptotic_range_satisfied
