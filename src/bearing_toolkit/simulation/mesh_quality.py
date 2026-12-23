# SPDX-License-Identifier: Apache-2.0
"""Ansys-independent summaries of per-cell CFD mesh quality metrics."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class MeshMetricSummary:
    """Minimum, arithmetic mean, and maximum of a finite metric sample."""

    minimum: float
    mean: float
    maximum: float


@dataclass(frozen=True, slots=True)
class MeshQualityReport:
    """Cell count and quality summaries for one exported mesh."""

    cell_count: int
    skewness: MeshMetricSummary
    orthogonal_quality: MeshMetricSummary
    aspect_ratio: MeshMetricSummary
    wall_y_plus: MeshMetricSummary | None


def _values(name: str, values: Sequence[float]) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise TypeError(f"{name} must be a non-empty numeric sequence")
    if not values:
        raise ValueError(f"{name} must not be empty")
    normalized: list[float] = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{name} values must be finite numbers")
        normalized.append(float(value))
    return tuple(normalized)


def _summarize(values: tuple[float, ...]) -> MeshMetricSummary:
    return MeshMetricSummary(
        minimum=min(values),
        mean=sum(values) / len(values),
        maximum=max(values),
    )


def assess_mesh_quality(
    *,
    skewness: Sequence[float],
    orthogonal_quality: Sequence[float],
    aspect_ratio: Sequence[float],
    wall_y_plus: Sequence[float] | None = None,
) -> MeshQualityReport:
    """Summarize per-cell mesh metrics and reject invalid or misaligned data.

    Skewness and orthogonal quality follow the common Fluent conventions and
    must lie in [0, 1]. Aspect ratio must be at least 1. ``wall_y_plus`` is an
    optional wall-adjacent-cell sample and may contain a different number of
    values from the volume-cell metrics. The caller supplies the values read from
    its mesh or solver; this function does not access Fluent or infer unavailable
    mesh data.
    """
    skew = _values("skewness", skewness)
    orthogonal = _values("orthogonal_quality", orthogonal_quality)
    aspect = _values("aspect_ratio", aspect_ratio)
    cell_count = len(skew)
    if len(orthogonal) != cell_count or len(aspect) != cell_count:
        raise ValueError("skewness, orthogonal_quality, and aspect_ratio must have equal lengths")
    if any(value < 0.0 or value > 1.0 for value in skew):
        raise ValueError("skewness values must be between 0 and 1")
    if any(value < 0.0 or value > 1.0 for value in orthogonal):
        raise ValueError("orthogonal_quality values must be between 0 and 1")
    if any(value < 1.0 for value in aspect):
        raise ValueError("aspect_ratio values must be at least 1")

    y_plus = None
    if wall_y_plus is not None:
        y_plus_values = _values("wall_y_plus", wall_y_plus)
        if any(value < 0.0 for value in y_plus_values):
            raise ValueError("wall_y_plus values must be non-negative")
        y_plus = _summarize(y_plus_values)

    return MeshQualityReport(
        cell_count=cell_count,
        skewness=_summarize(skew),
        orthogonal_quality=_summarize(orthogonal),
        aspect_ratio=_summarize(aspect),
        wall_y_plus=y_plus,
    )
