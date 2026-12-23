# SPDX-License-Identifier: Apache-2.0
"""Couple supported bearing estimates into one traceable workflow report."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from bearing_toolkit.calculations.bearing_life import (
    BearingLifeResult,
    calculate_basic_rating_life,
)
from bearing_toolkit.calculations.load_distribution import (
    RadialLoadDistribution,
    calculate_radial_load_distribution,
)
from bearing_toolkit.cfd.lubrication import (
    FlowPassage,
    InternalFlowResult,
    calculate_internal_flow,
)
from bearing_toolkit.cfd.rotating_wall import (
    RotatingWallCaseConfig,
    RotatingWallPreparation,
    prepare_rotating_wall_case,
)
from bearing_toolkit.cfd.viscosity_temperature import (
    LubricantTemperatureModel,
    TemperatureDependentLubricantState,
)
from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.dynamics.frequencies import (
    BearingFrequencies,
    calculate_bearing_frequencies,
)
from bearing_toolkit.geometry.bearing_cfd import build_bearing_cfd_layout
from bearing_toolkit.meshing.bearing_cfd import (
    BearingCfdMeshPlan,
    prepare_bearing_cfd_mesh,
)
from bearing_toolkit.thermal.steady_state import (
    CylindricalWallThermalResult,
    calculate_cylindrical_wall_heat_transfer,
)


@dataclass(frozen=True, slots=True)
class ThermalBoundaryInput:
    """Optional inner-ring radial thermal-resistance boundary conditions."""

    ring_thermal_conductivity_w_mk: float
    inner_convection_coefficient_w_m2k: float
    outer_convection_coefficient_w_m2k: float
    ambient_temperature_k: float

    def __post_init__(self) -> None:
        for field_name in (
            "ring_thermal_conductivity_w_mk",
            "inner_convection_coefficient_w_m2k",
            "outer_convection_coefficient_w_m2k",
            "ambient_temperature_k",
        ):
            value = getattr(self, field_name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{field_name} must be finite and positive")


@dataclass(frozen=True, slots=True)
class BearingEngineeringWorkflowInput:
    """Validated SI inputs for a reduced-order bearing engineering workflow."""

    bearing: BearingGeometry
    radial_load_n: float
    shaft_speed_rpm: float
    dynamic_load_rating_n: float
    life_bearing_type: str
    lubricant_model: LubricantTemperatureModel
    operating_temperature_c: float
    flow_passage: FlowPassage
    volumetric_flow_rate_m3_s: float
    mesh_output_path: str | Path
    global_mesh_size_m: float
    load_direction_deg: float = 0.0
    thermal_boundary: ThermalBoundaryInput | None = None
    rotating_wall_case: RotatingWallCaseConfig | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.bearing, BearingGeometry):
            raise TypeError("bearing must be BearingGeometry")
        if not isinstance(self.lubricant_model, LubricantTemperatureModel):
            raise TypeError("lubricant_model must be LubricantTemperatureModel")
        if not isinstance(self.flow_passage, FlowPassage):
            raise TypeError("flow_passage must be FlowPassage")
        for field_name in (
            "radial_load_n",
            "shaft_speed_rpm",
            "dynamic_load_rating_n",
            "global_mesh_size_m",
        ):
            value = getattr(self, field_name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{field_name} must be finite and positive")
        for field_name in ("operating_temperature_c", "load_direction_deg"):
            value = getattr(self, field_name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError(f"{field_name} must be finite")
        if (
            isinstance(self.volumetric_flow_rate_m3_s, bool)
            or not isinstance(self.volumetric_flow_rate_m3_s, (int, float))
            or not isfinite(self.volumetric_flow_rate_m3_s)
            or self.volumetric_flow_rate_m3_s < 0.0
        ):
            raise ValueError("volumetric_flow_rate_m3_s must be finite and non-negative")
        if self.life_bearing_type not in {"ball", "roller"}:
            raise ValueError("life_bearing_type must be 'ball' or 'roller'")
        bearing_label = self.bearing.bearing_type.casefold()
        inferred_type = (
            "ball" if "ball" in bearing_label else "roller" if "roller" in bearing_label else None
        )
        if inferred_type is not None and inferred_type != self.life_bearing_type:
            raise ValueError("life_bearing_type does not match bearing.bearing_type")
        if not isinstance(self.mesh_output_path, (str, Path)) or not str(
            self.mesh_output_path
        ).strip():
            raise ValueError("mesh_output_path must be a non-empty path")
        if self.thermal_boundary is not None and not isinstance(
            self.thermal_boundary, ThermalBoundaryInput
        ):
            raise TypeError("thermal_boundary must be ThermalBoundaryInput or None")
        if self.rotating_wall_case is not None and not isinstance(
            self.rotating_wall_case, RotatingWallCaseConfig
        ):
            raise TypeError("rotating_wall_case must be RotatingWallCaseConfig or None")
        if self.rotating_wall_case is not None:
            operating_temperature_k = self.operating_temperature_c + 273.15
            case_temperature_k = self.rotating_wall_case.lubricant_temperature_k
            if abs(case_temperature_k - operating_temperature_k) > 1.0e-6:
                raise ValueError("rotating-wall and workflow lubricant temperatures must match")


@dataclass(frozen=True, slots=True)
class WorkflowValidationCheck:
    """One explicit engineering balance or model-screening check."""

    name: str
    value: float
    limit: float
    units: str
    passed: bool


@dataclass(frozen=True, slots=True)
class BearingEngineeringWorkflowReport:
    """Integrated analytical estimates and CFD preparation metadata."""

    schema_version: str
    bearing_designation: str
    operating_temperature_c: float
    radial_load_n: float
    shaft_speed_rpm: float
    lubricant_state: TemperatureDependentLubricantState
    radial_load_distribution: RadialLoadDistribution
    basic_rating_life: BearingLifeResult
    internal_flow: InternalFlowResult
    bearing_frequencies: BearingFrequencies | None
    thermal_estimate: CylindricalWallThermalResult | None
    rotating_wall_estimate: RotatingWallPreparation | None
    cfd_mesh_plan: BearingCfdMeshPlan
    validation_checks: tuple[WorkflowValidationCheck, ...]
    live_cfd_run_completed: bool
    assumptions: tuple[str, ...]

    @property
    def accepted(self) -> bool:
        """Return true when all implemented balance checks pass."""
        return bool(self.validation_checks) and all(
            check.passed for check in self.validation_checks
        )


def run_bearing_engineering_workflow(
    inputs: BearingEngineeringWorkflowInput,
) -> BearingEngineeringWorkflowReport:
    """Run analytical estimates and CFD mesh preparation without solving CFD.

    Bearing life, radial load, passage flow, temperature-dependent lubricant,
    vibration frequencies, and optional thermal/Couette estimates retain their
    own documented assumptions. The generated report always marks the live CFD
    run incomplete because this orchestration does not launch Fluent.
    """
    if not isinstance(inputs, BearingEngineeringWorkflowInput):
        raise TypeError("inputs must be BearingEngineeringWorkflowInput")

    lubricant_state = inputs.lubricant_model.evaluate(inputs.operating_temperature_c)
    lubricant = inputs.lubricant_model.lubricant_properties_at(
        inputs.operating_temperature_c
    )
    load_distribution = calculate_radial_load_distribution(
        inputs.bearing,
        inputs.radial_load_n,
        inputs.load_direction_deg,
    )
    life = calculate_basic_rating_life(
        inputs.dynamic_load_rating_n,
        inputs.radial_load_n,
        inputs.shaft_speed_rpm,
        inputs.life_bearing_type,
    )
    flow = calculate_internal_flow(
        lubricant,
        inputs.flow_passage,
        inputs.volumetric_flow_rate_m3_s,
    )
    frequencies = (
        calculate_bearing_frequencies(inputs.bearing, inputs.shaft_speed_rpm)
        if "ball" in inputs.bearing.bearing_type.casefold()
        else None
    )
    layout = build_bearing_cfd_layout(inputs.bearing)
    mesh_plan = prepare_bearing_cfd_mesh(
        layout,
        inputs.mesh_output_path,
        global_mesh_size_m=inputs.global_mesh_size_m,
    )

    thermal = None
    if inputs.thermal_boundary is not None:
        boundary = inputs.thermal_boundary
        thermal = calculate_cylindrical_wall_heat_transfer(
            inner_radius_m=inputs.bearing.bore_diameter_m / 2.0,
            outer_radius_m=layout.inner_ring.outer_radius_m,
            length_m=inputs.bearing.width_m,
            thermal_conductivity_w_mk=boundary.ring_thermal_conductivity_w_mk,
            inner_convection_coefficient_w_m2k=(
                boundary.inner_convection_coefficient_w_m2k
            ),
            outer_convection_coefficient_w_m2k=(
                boundary.outer_convection_coefficient_w_m2k
            ),
            inner_fluid_temperature_k=inputs.operating_temperature_c + 273.15,
            outer_fluid_temperature_k=boundary.ambient_temperature_k,
        )
    torque = (
        prepare_rotating_wall_case(inputs.rotating_wall_case)
        if inputs.rotating_wall_case is not None
        else None
    )

    load_error_percent = (
        abs(load_distribution.reconstructed_radial_load_n - inputs.radial_load_n)
        / inputs.radial_load_n
        * 100.0
    )
    expected_mass_flow = lubricant.density_kg_m3 * inputs.volumetric_flow_rate_m3_s
    mass_error = abs(flow.mass_flow_rate_kg_s - expected_mass_flow)
    checks = (
        WorkflowValidationCheck(
            name="radial_force_reconstruction_error",
            value=load_error_percent,
            limit=1.0e-6,
            units="percent",
            passed=load_error_percent <= 1.0e-6,
        ),
        WorkflowValidationCheck(
            name="passage_mass_flow_balance_error",
            value=mass_error,
            limit=1.0e-12,
            units="kg/s",
            passed=mass_error <= 1.0e-12,
        ),
    )
    return BearingEngineeringWorkflowReport(
        schema_version="1.0",
        bearing_designation=inputs.bearing.designation,
        operating_temperature_c=float(inputs.operating_temperature_c),
        radial_load_n=float(inputs.radial_load_n),
        shaft_speed_rpm=float(inputs.shaft_speed_rpm),
        lubricant_state=lubricant_state,
        radial_load_distribution=load_distribution,
        basic_rating_life=life,
        internal_flow=flow,
        bearing_frequencies=frequencies,
        thermal_estimate=thermal,
        rotating_wall_estimate=torque,
        cfd_mesh_plan=mesh_plan,
        validation_checks=checks,
        live_cfd_run_completed=False,
        assumptions=(
            "Radial load distribution assumes zero clearance and zero contact angle.",
            "Basic L10 rating life uses the applied radial load as equivalent dynamic load.",
            "Passage flow assumes steady incompressible flow with constant properties.",
            "Thermal and rotating-wall estimates are included only when inputs are supplied.",
            "CFD geometry and mesh output are preparation metadata; Fluent was not run.",
        ),
    )
