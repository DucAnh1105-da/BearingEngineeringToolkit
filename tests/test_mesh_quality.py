import pytest

from bearing_toolkit.simulation.mesh_quality import assess_mesh_quality


def test_mesh_quality_reports_cell_count_and_metric_ranges() -> None:
    report = assess_mesh_quality(
        skewness=(0.1, 0.4, 0.7),
        orthogonal_quality=(0.9, 0.7, 0.5),
        aspect_ratio=(1.0, 2.0, 6.0),
        wall_y_plus=(0.5, 1.0, 2.5),
    )

    assert report.cell_count == 3
    assert report.skewness.minimum == pytest.approx(0.1)
    assert report.skewness.mean == pytest.approx(0.4)
    assert report.skewness.maximum == pytest.approx(0.7)
    assert report.orthogonal_quality.minimum == pytest.approx(0.5)
    assert report.aspect_ratio.maximum == pytest.approx(6.0)
    assert report.wall_y_plus is not None
    assert report.wall_y_plus.mean == pytest.approx(4.0 / 3.0)


def test_wall_resolution_is_optional() -> None:
    report = assess_mesh_quality(
        skewness=(0.0, 0.2),
        orthogonal_quality=(0.8, 1.0),
        aspect_ratio=(1.0, 3.0),
    )

    assert report.wall_y_plus is None


def test_wall_resolution_can_sample_wall_adjacent_cells_only() -> None:
    report = assess_mesh_quality(
        skewness=(0.1, 0.2, 0.3),
        orthogonal_quality=(0.8, 0.9, 1.0),
        aspect_ratio=(1.0, 2.0, 3.0),
        wall_y_plus=(0.5,),
    )

    assert report.cell_count == 3
    assert report.wall_y_plus is not None
    assert report.wall_y_plus.maximum == pytest.approx(0.5)


@pytest.mark.parametrize(
    ("field", "values", "message"),
    [
        ("skewness", (0.1, 1.1), "between 0 and 1"),
        ("orthogonal_quality", (-0.1, 0.9), "between 0 and 1"),
        ("aspect_ratio", (0.9, 2.0), "at least 1"),
        ("skewness", (0.2, float("nan")), "finite numbers"),
    ],
)
def test_rejects_invalid_metric_values(field: str, values: tuple, message: str) -> None:
    metrics = {
        "skewness": (0.1, 0.2),
        "orthogonal_quality": (0.8, 0.9),
        "aspect_ratio": (1.0, 2.0),
    }
    metrics[field] = values

    with pytest.raises(ValueError, match=message):
        assess_mesh_quality(**metrics)


def test_rejects_metrics_with_different_cell_counts() -> None:
    with pytest.raises(ValueError, match="equal lengths"):
        assess_mesh_quality(
            skewness=(0.1, 0.2),
            orthogonal_quality=(0.8,),
            aspect_ratio=(1.0, 2.0),
        )


@pytest.mark.parametrize("wall_y_plus", [(), (-0.1, 1.0), (0.0, float("inf"))])
def test_rejects_invalid_wall_resolution(wall_y_plus: tuple) -> None:
    with pytest.raises(ValueError):
        assess_mesh_quality(
            skewness=(0.1, 0.2),
            orthogonal_quality=(0.8, 0.9),
            aspect_ratio=(1.0, 2.0),
            wall_y_plus=wall_y_plus,
        )
