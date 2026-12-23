# SPDX-License-Identifier: Apache-2.0
"""A reproducible laminar circular-pipe CFD workflow for PyFluent."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite, pi
from pathlib import Path
from typing import Any

from bearing_toolkit.cfd.lubrication import LubricantProperties
from bearing_toolkit.cfd.pressure_drop import (
    CircularOilFeedPassage,
    calculate_laminar_pressure_drop,
)
from bearing_toolkit.simulation.fluent_monitors import (
    configure_laminar_pipe_monitors,
)
from bearing_toolkit.simulation.mesh_diagnostics import (
    validate_fluent_pipe_mesh,
)


@dataclass(frozen=True, slots=True)
class LaminarPipeCaseConfig:
    """Physical inputs and Fluent zone names for a circular oil-feed case."""

    passage: CircularOilFeedPassage
    lubricant: LubricantProperties
    volumetric_flow_rate_m3_s: float
    iterations: int = 300
    fluid_zone_name: str = "fluid"
    inlet_zone_name: str = "inlet"
    outlet_zone_name: str = "outlet"
    wall_zone_name: str = "wall"
    material_name: str = "bearing-oil"
    outlet_gauge_pressure_pa: float = 0.0
    create_report_monitors: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.passage, CircularOilFeedPassage):
            raise TypeError("passage must be a CircularOilFeedPassage instance")
        if not isinstance(self.lubricant, LubricantProperties):
            raise TypeError("lubricant must be a LubricantProperties instance")
        if (
            isinstance(self.volumetric_flow_rate_m3_s, bool)
            or not isinstance(self.volumetric_flow_rate_m3_s, (int, float))
            or not isfinite(self.volumetric_flow_rate_m3_s)
            or self.volumetric_flow_rate_m3_s <= 0.0
        ):
            raise ValueError("volumetric_flow_rate_m3_s must be finite and positive")
        if isinstance(self.iterations, bool) or not isinstance(self.iterations, int):
            raise TypeError("iterations must be an integer")
        if self.iterations < 1:
            raise ValueError("iterations must be at least 1")
        for name in (
            "fluid_zone_name",
            "inlet_zone_name",
            "outlet_zone_name",
            "wall_zone_name",
            "material_name",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must not be empty")
        if not isinstance(self.create_report_monitors, bool):
            raise TypeError("create_report_monitors must be a boolean")
        if (
            isinstance(self.outlet_gauge_pressure_pa, bool)
            or not isinstance(self.outlet_gauge_pressure_pa, (int, float))
            or not isfinite(self.outlet_gauge_pressure_pa)
        ):
            raise ValueError("outlet_gauge_pressure_pa must be finite")


@dataclass(frozen=True, slots=True)
class LaminarPipeCFDResult:
    """CFD pressure result and analytical comparison for a pipe-flow case."""

    inlet_absolute_pressure_pa: float
    outlet_absolute_pressure_pa: float
    cfd_pressure_drop_pa: float
    analytical_pressure_drop_pa: float
    relative_error_percent: float
    mean_velocity_m_s: float
    reynolds_number: float
    iterations: int
    residual_iterations: int
    final_residuals: tuple[tuple[str, float], ...]


def _set_laminar_model(models: Any) -> None:
    """Select the laminar model across supported PyFluent settings layouts."""
    children = models.child_names
    model_group_name = "turbulence" if "turbulence" in children else "viscous"
    getattr(models, model_group_name).model.set_state("laminar")


def _read_final_residuals(monitors: Any) -> tuple[int, tuple[tuple[str, float], ...]]:
    """Extract final residual values from Fluent's residual monitor set."""
    monitor_names = monitors.get_monitor_set_names()
    if "residual" not in monitor_names:
        raise RuntimeError("Fluent residual monitor is unavailable")

    iterations, residual_series = monitors.get_monitor_set_data(
        monitor_set_name="residual"
    )
    if len(iterations) == 0:
        raise RuntimeError("Fluent residual monitor returned no iteration data")
    if not isinstance(residual_series, Mapping):
        raise TypeError("Fluent residual monitor data must be a mapping")

    final_values: list[tuple[str, float]] = []
    for name, values in sorted(residual_series.items()):
        if len(values) == 0:
            raise RuntimeError(f"Fluent residual series {name!r} is empty")
        value = float(values[-1])
        if not isfinite(value) or value < 0.0:
            raise RuntimeError(
                f"Fluent residual series {name!r} returned an invalid final value"
            )
        final_values.append((str(name), value))

    if not final_values:
        raise RuntimeError("Fluent residual monitor returned no residual series")
    return int(iterations[-1]), tuple(final_values)


def run_laminar_pipe_case(
    session: Any,
    mesh_path: str | Path,
    config: LaminarPipeCaseConfig,
) -> LaminarPipeCFDResult:
    """Load a Fluent-native mesh, configure, solve, and compare pipe flow.

    The supplied mesh must be a Fluent CFF .msh.h5 or GAMBIT Neutral .neu
    file and contain the configured fluid, inlet, outlet, and wall zone names.
    The inlet is a
    uniform velocity boundary; the outlet is a pressure outlet. The workflow
    uses a constant-property Newtonian oil, a laminar viscous model, and a
    stationary no-slip wall. It does not enable energy, cavitation, or
    multiphase physics.

    Pressure comparison uses area-averaged absolute pressure at the inlet and
    outlet boundaries. The analytical reference is fully developed
    Hagen-Poiseuille flow; inlet development and end effects can therefore
    contribute to the CFD discrepancy.
    """
    if not isinstance(config, LaminarPipeCaseConfig):
        raise TypeError("config must be a LaminarPipeCaseConfig instance")
    if not isinstance(mesh_path, (str, Path)) or not str(mesh_path).strip():
        raise ValueError("mesh_path must be a non-empty path")

    analytical = calculate_laminar_pressure_drop(
        config.lubricant,
        config.passage,
        config.volumetric_flow_rate_m3_s,
    )
    validate_fluent_pipe_mesh(
        session,
        mesh_path,
        fluid_zone_name=config.fluid_zone_name,
        inlet_zone_name=config.inlet_zone_name,
        outlet_zone_name=config.outlet_zone_name,
        wall_zone_name=config.wall_zone_name,
    )
    client = session.client

    setup = client.settings.setup
    boundaries = setup.boundary_conditions
    boundaries.set_zone_type(
        zone_list=[config.inlet_zone_name],
        new_type="velocity-inlet",
    )
    boundaries.set_zone_type(
        zone_list=[config.outlet_zone_name],
        new_type="pressure-outlet",
    )
    boundaries.set_zone_type(
        zone_list=[config.wall_zone_name],
        new_type="wall",
    )

    setup.materials.fluid[config.material_name] = {
        "density": {
            "option": "constant",
            "value": config.lubricant.density_kg_m3,
        },
        "viscosity": {
            "option": "constant",
            "value": config.lubricant.dynamic_viscosity_pa_s,
        },
        "specific_heat": {
            "option": "constant",
            "value": config.lubricant.specific_heat_j_kgk,
        },
        "thermal_conductivity": {
            "option": "constant",
            "value": config.lubricant.thermal_conductivity_w_mk,
        },
    }
    setup.cell_zone_conditions.fluid[
        config.fluid_zone_name
    ].general.material.set_state(config.material_name)

    _set_laminar_model(setup.models)
    area = pi * config.passage.diameter_m**2 / 4.0
    velocity = config.volumetric_flow_rate_m3_s / area
    inlet = boundaries.velocity_inlet[config.inlet_zone_name]
    inlet.momentum.velocity_magnitude.value.set_state(velocity)
    outlet = boundaries.pressure_outlet[config.outlet_zone_name]
    outlet.momentum.gauge_pressure.value.set_state(
        config.outlet_gauge_pressure_pa
    )

    if config.create_report_monitors:
        configure_laminar_pipe_monitors(
            client.settings,
            inlet_zone_name=config.inlet_zone_name,
            outlet_zone_name=config.outlet_zone_name,
        )

    client.settings.solution.initialization.hybrid_initialize()
    client.settings.solution.run_calculation.iterate(
        iter_count=config.iterations
    )
    residual_iterations, final_residuals = _read_final_residuals(
        client.monitors
    )

    reduction = client.fields.reduction
    inlet_pressure = float(
        reduction.area_average(
            expression="AbsolutePressure",
            locations=[config.inlet_zone_name],
        )
    )
    outlet_pressure = float(
        reduction.area_average(
            expression="AbsolutePressure",
            locations=[config.outlet_zone_name],
        )
    )
    if not isfinite(inlet_pressure) or not isfinite(outlet_pressure):
        raise RuntimeError(
            "Fluent returned a non-finite area-averaged absolute pressure"
        )
    cfd_pressure_drop = inlet_pressure - outlet_pressure
    if not isfinite(cfd_pressure_drop) or cfd_pressure_drop <= 0.0:
        raise RuntimeError(
            "Fluent returned a non-positive pressure drop; check boundary "
            "zone assignment, flow direction, and solver stability"
        )
    relative_error = (
        abs(cfd_pressure_drop - analytical.pressure_drop_pa)
        / analytical.pressure_drop_pa
        * 100.0
    )

    return LaminarPipeCFDResult(
        inlet_absolute_pressure_pa=inlet_pressure,
        outlet_absolute_pressure_pa=outlet_pressure,
        cfd_pressure_drop_pa=cfd_pressure_drop,
        analytical_pressure_drop_pa=analytical.pressure_drop_pa,
        relative_error_percent=relative_error,
        mean_velocity_m_s=analytical.mean_velocity_m_s,
        reynolds_number=analytical.reynolds_number,
        iterations=config.iterations,
        residual_iterations=residual_iterations,
        final_residuals=final_residuals,
    )
