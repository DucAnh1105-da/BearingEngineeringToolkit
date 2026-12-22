"""Run a matched three-grid Fluent study and calculate pressure-drop GCI.

Each mesh is solved in a fresh Fluent session to avoid state leakage.
Usage:
    python examples/cfd/run_three_grid_study.py coarse.neu medium.neu fine.neu
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from bearing_toolkit.cfd import CircularOilFeedPassage, LubricantProperties
from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)
from bearing_toolkit.simulation.laminar_pipe import (
    LaminarPipeCaseConfig,
    run_laminar_pipe_case,
)
from bearing_toolkit.simulation.laminar_pipe_validation import (
    LaminarPipeAcceptanceCriteria,
    assess_laminar_pipe_result,
)
from bearing_toolkit.simulation.mesh_diagnostics import inspect_fluent_mesh
from bearing_toolkit.simulation.mesh_independence import (
    MeshStudyPoint,
    assess_mesh_independence,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coarse_mesh", type=Path)
    parser.add_argument("medium_mesh", type=Path)
    parser.add_argument("fine_mesh", type=Path)
    parser.add_argument("--flow-rate", type=float, default=1.0e-6, help="m^3/s")
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--cores", type=int, default=2)
    parser.add_argument("--residual-tolerance", type=float, default=1.0e-5)
    parser.add_argument("--max-pressure-error-percent", type=float, default=5.0)
    parser.add_argument("--output", type=Path, default=Path("reports/mesh_study.json"))
    args = parser.parse_args()

    oil = LubricantProperties(
        name="Reference mineral oil",
        density_kg_m3=860.0,
        dynamic_viscosity_pa_s=0.046,
        specific_heat_j_kgk=1900.0,
        thermal_conductivity_w_mk=0.13,
    )
    passage = CircularOilFeedPassage(diameter_m=0.01, length_m=0.5)
    case = LaminarPipeCaseConfig(
        passage=passage,
        lubricant=oil,
        volumetric_flow_rate_m3_s=args.flow_rate,
        iterations=args.iterations,
    )
    criteria = LaminarPipeAcceptanceCriteria(
        residual_tolerance=args.residual_tolerance,
        max_pressure_error_percent=args.max_pressure_error_percent,
    )

    points: list[MeshStudyPoint] = []
    runs: list[dict[str, object]] = []
    for mesh_path in (args.coarse_mesh, args.medium_mesh, args.fine_mesh):
        resolved_mesh = mesh_path.expanduser().resolve()
        if not resolved_mesh.is_file():
            parser.error(f"Mesh file does not exist: {resolved_mesh}")

        with FluentSession.launch(
            FluentSessionConfig(processor_count=args.cores)
        ) as session:
            session.read_fluent_mesh(resolved_mesh)
            session.client.settings.mesh.check()
            mesh_report = inspect_fluent_mesh(session)
            fluid_zones = [
                zone for zone in mesh_report.cell_zones if zone.name == "fluid"
            ]
            cell_count = sum(zone.entity_count for zone in fluid_zones)
            if cell_count < 1:
                raise RuntimeError(
                    f"No cells were reported in the required fluid zone for {resolved_mesh}"
                )
            fluent_version = session.product_version
            result = run_laminar_pipe_case(session, resolved_mesh, case)

        acceptance = assess_laminar_pipe_result(result, criteria)
        mesh_name = resolved_mesh.stem
        points.append(
            MeshStudyPoint(
                mesh_name=mesh_name,
                cell_count=cell_count,
                pressure_drop_pa=result.cfd_pressure_drop_pa,
            )
        )
        runs.append(
            {
                "mesh_path": str(resolved_mesh),
                "mesh_name": mesh_name,
                "cell_count": cell_count,
                "fluent_version": fluent_version,
                "result": asdict(result),
                "acceptance": asdict(acceptance),
            }
        )

    all_meshes_residuals_converged = all(
        run["acceptance"]["residuals_converged"] for run in runs
    )
    gci_report = None
    gci_error = None
    if all_meshes_residuals_converged:
        try:
            gci_report = asdict(assess_mesh_independence(tuple(points)))
        except ValueError as exc:
            gci_error = str(exc)
    else:
        gci_error = (
            "At least one mesh failed the configured final-residual screening."
        )

    output = {
        "study": {
            "method": "three-grid Richardson extrapolation and GCI",
            "flow_rate_m3_s": args.flow_rate,
            "iterations_per_mesh": args.iterations,
            "cores_per_session": args.cores,
            "same_case_configuration_used": True,
            "acceptance_criteria": asdict(criteria),
            "all_meshes_residuals_converged": all_meshes_residuals_converged,
        },
        "runs": runs,
        "mesh_independence": gci_report,
        "mesh_independence_error": gci_error,
        "limitations": [
            "A fixed iteration count does not guarantee solver convergence.",
            "GCI assumes systematic, geometrically similar mesh refinement.",
            "Cell-count-derived characteristic size is an approximation.",
            "A passing GCI does not validate the physical model or boundary conditions.",
        ],
    }
    serialized = json.dumps(output, indent=2, allow_nan=False)
    print(serialized)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(serialized + "\n", encoding="utf-8")
    print(f"Study report written to: {args.output.resolve()}")
    if gci_report is None:
        raise SystemExit(
            "Mesh study not accepted; inspect the JSON report and solver results."
        )


if __name__ == "__main__":
    main()
