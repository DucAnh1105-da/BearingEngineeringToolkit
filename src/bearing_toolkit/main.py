# SPDX-License-Identifier: Apache-2.0
"""Unified command-line interface for analysis and environment diagnostics."""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from bearing_toolkit import __version__
from bearing_toolkit.cfd.fluent_preflight import diagnose_fluent_environment
from bearing_toolkit.cfd.lubrication import FlowPassage, LubricantProperties
from bearing_toolkit.cfd.rotating_wall import RotatingWallCaseConfig
from bearing_toolkit.cfd.viscosity_temperature import LubricantTemperatureModel
from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.simulation.export import export_simulation_report
from bearing_toolkit.workflows.bearing_engineering import (
    BearingEngineeringWorkflowInput,
    ThermalBoundaryInput,
    run_bearing_engineering_workflow,
)


def _workflow_inputs(payload: dict[str, Any]) -> BearingEngineeringWorkflowInput:
    """Build validated workflow inputs from the documented JSON structure."""
    if payload.get("schema_version") != "1.0":
        raise ValueError("workflow configuration schema_version must be '1.0'")
    try:
        geometry = BearingGeometry(**payload["bearing"])
        lubricant_data = payload["lubricant"]
        base_properties = LubricantProperties(
            name=lubricant_data["name"],
            density_kg_m3=lubricant_data["density_kg_m3"],
            dynamic_viscosity_pa_s=lubricant_data["dynamic_viscosity_pa_s"],
            specific_heat_j_kgk=lubricant_data["specific_heat_j_kgk"],
            thermal_conductivity_w_mk=lubricant_data["thermal_conductivity_w_mk"],
        )
        temperature_model = LubricantTemperatureModel(
            base_properties=base_properties,
            low_temperature_c=lubricant_data["low_temperature_c"],
            low_kinematic_viscosity_cst=lubricant_data[
                "low_kinematic_viscosity_cst"
            ],
            high_temperature_c=lubricant_data["high_temperature_c"],
            high_kinematic_viscosity_cst=lubricant_data[
                "high_kinematic_viscosity_cst"
            ],
            density_reference_temperature_c=_density_reference_temperature_c(
                lubricant_data
            ),
            volumetric_expansion_coefficient_per_k=_volumetric_expansion_coefficient(
                lubricant_data
            ),
        )
        operating = payload["operating"]
        passage = FlowPassage(**payload["flow_passage"])
        mesh = payload["mesh"]
        thermal_data = payload.get("thermal_boundary")
        thermal = ThermalBoundaryInput(**thermal_data) if thermal_data is not None else None
        torque_data = payload.get("rotating_wall")
        torque = None
        if torque_data is not None:
            torque = RotatingWallCaseConfig(
                lubricant_model=temperature_model,
                lubricant_temperature_k=operating["operating_temperature_c"] + 273.15,
                inner_radius_m=torque_data["inner_radius_m"],
                radial_gap_m=torque_data["radial_gap_m"],
                axial_length_m=torque_data["axial_length_m"],
                angular_velocity_rad_s=torque_data["angular_velocity_rad_s"],
                rotating_wall_zone_name=torque_data.get(
                    "rotating_wall_zone_name", "rotor-wall"
                ),
                stationary_wall_zone_name=torque_data.get(
                    "stationary_wall_zone_name", "housing-wall"
                ),
            )
        return BearingEngineeringWorkflowInput(
            bearing=geometry,
            radial_load_n=operating["radial_load_n"],
            shaft_speed_rpm=operating["shaft_speed_rpm"],
            dynamic_load_rating_n=operating["dynamic_load_rating_n"],
            life_bearing_type=operating["life_bearing_type"],
            lubricant_model=temperature_model,
            operating_temperature_c=operating["operating_temperature_c"],
            flow_passage=passage,
            volumetric_flow_rate_m3_s=operating["volumetric_flow_rate_m3_s"],
            mesh_output_path=mesh["output_path"],
            global_mesh_size_m=mesh["global_mesh_size_m"],
            load_direction_deg=operating.get("load_direction_deg", 0.0),
            thermal_boundary=thermal,
            rotating_wall_case=torque,
        )
    except KeyError as exc:
        raise ValueError(f"workflow configuration is missing field {exc.args[0]!r}") from exc


def _density_reference_temperature_c(lubricant_data: dict[str, Any]) -> float:
    """Read optional density-reference temperature using the model default."""
    return lubricant_data.get("density_reference_temperature_c", 40.0)


def _volumetric_expansion_coefficient(lubricant_data: dict[str, Any]) -> float:
    """Read optional volumetric expansion using the model default."""
    return lubricant_data.get("volumetric_expansion_coefficient_per_k", 0.0007)


def build_parser() -> argparse.ArgumentParser:
    """Create the standard-library command parser."""
    parser = argparse.ArgumentParser(prog="bearing-toolkit")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    commands = parser.add_subparsers(dest="command")
    preflight = commands.add_parser(
        "preflight",
        help="inspect Fluent prerequisites without starting a solver",
    )
    preflight.add_argument("--output", type=Path, help="optional JSON report path")
    workflow = commands.add_parser(
        "workflow",
        help="run analytical bearing estimates from a JSON configuration",
    )
    workflow.add_argument("config", type=Path, help="workflow configuration JSON")
    workflow.add_argument("--output", type=Path, help="optional JSON report path")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run a CLI subcommand and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        if args.command == "preflight":
            report = diagnose_fluent_environment()
            if args.output is not None:
                export_simulation_report(report, args.output)
                print(f"Preflight report written to {args.output}")
            else:
                print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
            return 0
        payload = json.loads(args.config.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("workflow configuration must contain a JSON object")
        report = run_bearing_engineering_workflow(_workflow_inputs(payload))
        if args.output is not None:
            export_simulation_report(report, args.output)
            print(f"Workflow report written to {args.output}")
        else:
            print(
                json.dumps(
                    {
                        "bearing_designation": report.bearing_designation,
                        "accepted": report.accepted,
                        "live_cfd_run_completed": report.live_cfd_run_completed,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        return 0 if report.accepted else 1
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
