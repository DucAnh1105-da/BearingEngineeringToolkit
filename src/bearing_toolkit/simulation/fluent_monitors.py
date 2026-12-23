# SPDX-License-Identifier: Apache-2.0
"""Automated Fluent report definitions and monitor plots for pipe CFD."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class FluentPipeMonitorSetup:
    """Names of report definitions and report-plot monitor sets."""

    pressure_inlet_definition: str
    pressure_outlet_definition: str
    mass_flow_inlet_definition: str
    mass_flow_outlet_definition: str
    pressure_inlet_monitor: str
    pressure_outlet_monitor: str
    mass_flow_inlet_monitor: str
    mass_flow_outlet_monitor: str
    residual_monitor: str = "residual"


def configure_laminar_pipe_monitors(
    settings: Any,
    *,
    inlet_zone_name: str = "inlet",
    outlet_zone_name: str = "outlet",
) -> FluentPipeMonitorSetup:
    """Create pressure and mass-flow report definitions with plots/files."""
    for name, value in (
        ("inlet_zone_name", inlet_zone_name),
        ("outlet_zone_name", outlet_zone_name),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if inlet_zone_name == outlet_zone_name:
        raise ValueError("inlet and outlet zone names must be different")

    try:
        surface_definitions = settings.solution.report_definitions.surface
    except AttributeError as exc:
        raise TypeError(
            "settings must expose solution.report_definitions.surface"
        ) from exc

    definitions = {
        "pressure-inlet": {
            "report_type": "surface-areaavg",
            "field": "static-pressure",
            "surface_names": [inlet_zone_name],
            "create_report_file": True,
            "create_report_plot": True,
        },
        "pressure-outlet": {
            "report_type": "surface-areaavg",
            "field": "static-pressure",
            "surface_names": [outlet_zone_name],
            "create_report_file": True,
            "create_report_plot": True,
        },
        "mass-flow-inlet": {
            "report_type": "surface-massflowrate",
            "surface_names": [inlet_zone_name],
            "create_report_file": True,
            "create_report_plot": True,
        },
        "mass-flow-outlet": {
            "report_type": "surface-massflowrate",
            "surface_names": [outlet_zone_name],
            "create_report_file": True,
            "create_report_plot": True,
        },
    }
    for name, definition in definitions.items():
        surface_definitions[name] = definition

    return FluentPipeMonitorSetup(
        pressure_inlet_definition="pressure-inlet",
        pressure_outlet_definition="pressure-outlet",
        mass_flow_inlet_definition="mass-flow-inlet",
        mass_flow_outlet_definition="mass-flow-outlet",
        pressure_inlet_monitor="pressure-inlet-rplot",
        pressure_outlet_monitor="pressure-outlet-rplot",
        mass_flow_inlet_monitor="mass-flow-inlet-rplot",
        mass_flow_outlet_monitor="mass-flow-outlet-rplot",
    )
