# V0.18 — Live Fluent Mesh Preflight Runner

## Purpose

The repository now includes a command-line runner that launches Ansys Fluent, loads a Fluent-native mesh, executes Fluent's mesh check, inspects zone metadata, and writes a machine-readable JSON report.

## Command

    python examples/cfd/validate_fluent_pipe_mesh.py path/to/pipe.msh.h5

Optional settings:

    --cores 2
    --fluid-zone fluid
    --inlet-zone inlet
    --outlet-zone outlet
    --wall-zone wall
    --output reports/pipe_mesh_check.json

## Report content

The JSON report contains:

- Fluent product version.
- Whether the Fluent mesh check completed.
- Cell-zone names, IDs, types, and entity counts.
- Face-zone names, IDs, types, and entity counts.

The validation fails before solver setup if the required fluid cell zone or any required inlet, outlet, or wall face zone is missing or empty.

## Environment requirements

This command must be run on a machine with an accessible Ansys Fluent installation and a valid license. The mesh must be a Fluent-native CFF file. The Gmsh mesh generator in this repository still writes Gmsh-format .msh files; it does not directly create the CFF file required by this runner.

## Verification status

CI tests use a mocked PyFluent session to verify the runner's orchestration and JSON-ready data structure. GitHub-hosted CI does not launch Ansys Fluent. A real import and mesh check must be run in the user's Ansys environment before marking the mesh interoperability workflow as live-validated.
