# SPDX-License-Identifier: Apache-2.0
"""External simulation application adapters and workflows."""

from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)
from bearing_toolkit.simulation.ansys_mechanical import (
    MechanicalSession,
    MechanicalSessionConfig,
)
from bearing_toolkit.simulation.ansys_workflows import (
    prepare_static_structural_model,
)
from bearing_toolkit.simulation.export import export_simulation_report
from bearing_toolkit.simulation.fluent_convergence import (
    FluentSolverConvergenceAssessment,
    assess_fluent_solver_convergence,
)
from bearing_toolkit.simulation.fluent_diagnostics import (
    FluentDiagnosticCheck,
    FluentEnvironmentReport,
    inspect_fluent_environment,
)
from bearing_toolkit.simulation.fluent_monitors import (
    FluentPipeMonitorSetup,
    configure_laminar_pipe_monitors,
)
from bearing_toolkit.simulation.laminar_pipe import (
    LaminarPipeCaseConfig,
    LaminarPipeCFDResult,
    run_laminar_pipe_case,
)
from bearing_toolkit.simulation.laminar_pipe_validation import (
    LaminarPipeAcceptanceCriteria,
    LaminarPipeAcceptanceReport,
    assess_laminar_pipe_result,
)
from bearing_toolkit.simulation.mesh_diagnostics import (
    FluentMeshReport,
    FluentPipeMeshValidationResult,
    FluentZoneSummary,
    inspect_fluent_mesh,
    validate_fluent_pipe_mesh,
    validate_pipe_mesh_zones,
)
from bearing_toolkit.simulation.mesh_independence import (
    MeshIndependenceReport,
    MeshStudyPoint,
    assess_mesh_independence,
)
from bearing_toolkit.simulation.mesh_quality import (
    MeshMetricSummary,
    MeshQualityReport,
    assess_mesh_quality,
)
from bearing_toolkit.simulation.rotating_wall import (
    RotatingWallConfigurationResult,
    RotatingWallValidationCheck,
    RotatingWallValidationReport,
    configure_rotating_wall_boundaries,
    validate_rotating_wall_configuration,
)
from bearing_toolkit.simulation.solver_convergence import (
    SolverConvergenceCriteria,
    SolverConvergenceReport,
    assess_solver_convergence,
)

__all__ = [
    "export_simulation_report",
    "FluentSession",
    "FluentSessionConfig",
    "FluentPipeMonitorSetup",
    "configure_laminar_pipe_monitors",
    "FluentDiagnosticCheck",
    "FluentEnvironmentReport",
    "inspect_fluent_environment",
    "FluentSolverConvergenceAssessment",
    "assess_fluent_solver_convergence",
    "FluentMeshReport",
    "FluentPipeMeshValidationResult",
    "FluentZoneSummary",
    "LaminarPipeCFDResult",
    "LaminarPipeCaseConfig",
    "LaminarPipeAcceptanceCriteria",
    "LaminarPipeAcceptanceReport",
    "assess_laminar_pipe_result",
    "MeshIndependenceReport",
    "MeshStudyPoint",
    "assess_mesh_independence",
    "MeshMetricSummary",
    "MeshQualityReport",
    "assess_mesh_quality",
    "SolverConvergenceCriteria",
    "SolverConvergenceReport",
    "assess_solver_convergence",
    "MechanicalSession",
    "MechanicalSessionConfig",
    "prepare_static_structural_model",
    "run_laminar_pipe_case",
    "RotatingWallConfigurationResult",
    "configure_rotating_wall_boundaries",
    "RotatingWallValidationCheck",
    "RotatingWallValidationReport",
    "validate_rotating_wall_configuration",
    "inspect_fluent_mesh",
    "validate_fluent_pipe_mesh",
    "validate_pipe_mesh_zones",
]
