# V0.17 — Fluent Mesh Preflight Diagnostics

## Purpose

Before solver setup, inspect the mesh loaded in Fluent and verify that the required named zones exist with the correct zone classes.

## PyFluent data source

The workflow uses the public solution-variable information API:

    zones_info = solver.fields.solution_variable_info.get_zones_info()

The returned zone inventory exposes names and per-zone metadata including zone ID, entity count, and thread type. The toolkit separates cell zones from face zones and validates the expected pipe-domain names.

## Required pipe mesh topology

| Name | Required mesh class | Expected role |
|---|---|---|
| fluid | Cell | Oil volume |
| inlet | Face | Velocity inlet |
| outlet | Face | Pressure outlet |
| wall | Face | Stationary no-slip wall |

The imported face-zone type may initially be wall; the V0.16 solver workflow explicitly converts the inlet and outlet to the required Fluent boundary types.

## Checks performed

- The fluid domain must be a cell zone.
- Inlet, outlet, and wall must each be face zones.
- The three boundary names must be distinct.
- Every required zone must have a non-zero entity count; unrelated empty zones do not block the pipe workflow.
- Unsupported Fluent thread types are rejected with an actionable error.

## Verification boundary

The automated tests use a mocked zone inventory. They verify validation logic, not a live Fluent import. A real mesh must still be loaded into Ansys Fluent to confirm its topology, zone names, mesh quality, and solver compatibility.
