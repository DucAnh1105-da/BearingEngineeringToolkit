"""Three-grid Richardson extrapolation and Grid Convergence Index assessment."""

from dataclasses import dataclass
from math import isfinite, log


@dataclass(frozen=True, slots=True)
class MeshStudyPoint:
    """One steady CFD result associated with a mesh cell count."""

    mesh_name: str
    cell_count: int
    pressure_drop_pa: float

    def __post_init__(self) -> None:
        if not isinstance(self.mesh_name, str) or not self.mesh_name.strip():
            raise ValueError("mesh_name must not be empty")
        if (
            isinstance(self.cell_count, bool)
            or not isinstance(self.cell_count, int)
            or self.cell_count < 1
        ):
            raise ValueError("cell_count must be a positive integer")
        if (
            isinstance(self.pressure_drop_pa, bool)
            or not isinstance(self.pressure_drop_pa, (int, float))
            or not isfinite(self.pressure_drop_pa)
            or self.pressure_drop_pa <= 0.0
        ):
            raise ValueError("pressure_drop_pa must be finite and positive")


@dataclass(frozen=True, slots=True)
class MeshIndependenceReport:
    """Three-grid convergence metrics; GCI is reported as a percentage."""

    coarse: MeshStudyPoint
    medium: MeshStudyPoint
    fine: MeshStudyPoint
    coarse_to_medium_refinement_ratio: float
    medium_to_fine_refinement_ratio: float
    apparent_order: float
    richardson_extrapolated_pressure_drop_pa: float
    fine_grid_gci_percent: float
    medium_grid_gci_percent: float
    fine_to_medium_pressure_change_percent: float
    asymptotic_range_indicator: float
    refinement_ratio_tolerance: float


def assess_mesh_independence(
    points: tuple[MeshStudyPoint, ...],
    *,
    safety_factor: float = 1.25,
    refinement_ratio_tolerance: float = 0.10,
) -> MeshIndependenceReport:
    """Calculate apparent order, Richardson extrapolation, and three-grid GCI.

    Points may be supplied in any order; they are sorted by increasing cell
    count. The method assumes geometrically similar, systematically refined
    meshes and monotonic convergence of the monitored scalar. It rejects
    oscillatory convergence and materially unequal adjacent refinement ratios.
    The returned GCI is an estimate, not proof that the physical model or
    boundary conditions are valid.
    """
    if not isinstance(points, tuple) or len(points) != 3:
        raise ValueError("exactly three MeshStudyPoint values are required")
    if any(not isinstance(point, MeshStudyPoint) for point in points):
        raise TypeError("points must contain only MeshStudyPoint values")
    for name, value in (
        ("safety_factor", safety_factor),
        ("refinement_ratio_tolerance", refinement_ratio_tolerance),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0.0
        ):
            raise ValueError(f"{name} must be finite and positive")
    if refinement_ratio_tolerance >= 1.0:
        raise ValueError("refinement_ratio_tolerance must be less than 1")

    coarse, medium, fine = sorted(points, key=lambda point: point.cell_count)
    if len({point.mesh_name for point in points}) != 3:
        raise ValueError("mesh_name values must be unique")
    if not coarse.cell_count < medium.cell_count < fine.cell_count:
        raise ValueError("cell counts must increase from coarse to fine")

    # For a fixed 3D domain, characteristic element size h is proportional
    # to N^(-1/3), where N is the number of cells.
    ratio_cm = (medium.cell_count / coarse.cell_count) ** (1.0 / 3.0)
    ratio_mf = (fine.cell_count / medium.cell_count) ** (1.0 / 3.0)
    ratio_mismatch = abs(ratio_cm - ratio_mf) / max(ratio_cm, ratio_mf)
    if ratio_mismatch > refinement_ratio_tolerance:
        raise ValueError(
            "adjacent refinement ratios are not sufficiently similar; "
            "use a systematic three-grid sequence"
        )

    delta_cm = medium.pressure_drop_pa - coarse.pressure_drop_pa
    delta_mf = fine.pressure_drop_pa - medium.pressure_drop_pa
    if delta_cm == 0.0 or delta_mf == 0.0 or delta_cm * delta_mf <= 0.0:
        raise ValueError(
            "pressure drop must converge monotonically across the three grids"
        )

    ratio_delta = abs(delta_cm / delta_mf)
    apparent_order = log(ratio_delta) / log(ratio_cm)
    if not isfinite(apparent_order) or apparent_order <= 0.0:
        raise ValueError("calculated apparent order must be finite and positive")

    extrapolation_denominator = ratio_mf**apparent_order - 1.0
    if extrapolation_denominator <= 0.0:
        raise ValueError("invalid Richardson extrapolation denominator")
    extrapolated = (
        fine.pressure_drop_pa
        + (fine.pressure_drop_pa - medium.pressure_drop_pa)
        / extrapolation_denominator
    )
    if not isfinite(extrapolated) or extrapolated <= 0.0:
        raise ValueError("Richardson extrapolated pressure drop is not positive")

    fine_relative_difference = abs(
        (fine.pressure_drop_pa - medium.pressure_drop_pa)
        / fine.pressure_drop_pa
    )
    medium_relative_difference = abs(
        (medium.pressure_drop_pa - coarse.pressure_drop_pa)
        / medium.pressure_drop_pa
    )
    fine_gci = (
        safety_factor
        * fine_relative_difference
        / extrapolation_denominator
        * 100.0
    )
    medium_gci = (
        safety_factor
        * medium_relative_difference
        / (ratio_cm**apparent_order - 1.0)
        * 100.0
    )
    asymptotic_indicator = medium_gci / (fine_gci * ratio_mf**apparent_order)
    return MeshIndependenceReport(
        coarse=coarse,
        medium=medium,
        fine=fine,
        coarse_to_medium_refinement_ratio=ratio_cm,
        medium_to_fine_refinement_ratio=ratio_mf,
        apparent_order=apparent_order,
        richardson_extrapolated_pressure_drop_pa=extrapolated,
        fine_grid_gci_percent=fine_gci,
        medium_grid_gci_percent=medium_gci,
        fine_to_medium_pressure_change_percent=fine_relative_difference * 100.0,
        asymptotic_range_indicator=asymptotic_indicator,
        refinement_ratio_tolerance=refinement_ratio_tolerance,
    )
