# V0.37 — PyFluent Rotating-Wall Boundary Automation

## Scope

This milestone applies rotating and stationary wall boundary conditions to an already imported Fluent mesh. It does not initialize or iterate the solver, enable the energy equation, or validate a converged solution.

The implementation follows the PyFluent solver-settings API documented in the official rotating-wall example and settings reference:

- [PyFluent steady vortex example](https://fluent.docs.pyansys.com/version/stable/examples/00-fluent/steady_vortex.html)
- [PyFluent wall momentum settings](https://fluent.docs.pyansys.com/version/stable/api/solver/_autosummary/settings/momentum_11.html)

## Boundary-condition mapping

The rotating wall receives:
- `wall_motion = "Moving Wall"`
- `relative = False` (absolute-frame wall motion)
- `velocity_spec = "Rotational"`
- `rotation_speed` from the signed angular velocity (rad/s)
- `rotation_axis_origin` from the supplied axis origin (m)
- `rotation_axis_direction` from the normalized axis vector

The stationary housing wall receives `wall_motion = "Stationary Wall"`.

The implementation uses `velocity_spec = "Rotational"`; it does not depend on the older `rotating` boolean setting, which the current PyFluent API marks deprecated.

## Example

The example expects an existing mesh with the configured wall names:

    python examples/cfd/configure_fluent_rotating_wall.py bearing_gap.msh.h5

The default names are `rotor-wall` and `housing-wall`. Adjust the configuration in the example to match the actual mesh. The mesh must be Fluent CFF `.msh.h5` or GAMBIT Neutral `.neu`; a Gmsh-format `.msh` file is not directly accepted by the session adapter.

The example launches Fluent, reads the mesh, and applies the two wall conditions. It does not initialize, iterate, or save the case.

## Safety and verification boundary

The function checks that both wall zones exist before changing either boundary. PyFluent setting calls are covered by mocked tests in CI. No live Fluent session has been used to verify the settings against the user's installed Ansys release. Version-specific live verification remains a separate milestone.

Before solving, inspect the resulting wall settings in Fluent, verify the rotation axis and sign convention, select the correct reference frame, enable the energy model if thermal effects are required, and validate the mesh across the oil gap.


## Read-back validation

After setting the wall conditions, `validate_rotating_wall_configuration` reads the active settings back from Fluent and compares:
- Rotating/stationary wall motion states.
- Absolute-frame motion flag.
- Rotational velocity specification.
- Angular speed.
- Rotation-axis origin and normalized direction.

The function returns a structured report with one pass/fail check per setting. Missing zones or inaccessible settings are reported as failures; the function does not silently assume that a submitted setting was accepted.

The example now applies the boundary conditions and performs this read-back check. It still does not initialize, iterate, save, or validate a converged flow solution.
