# V0.41 — Rotating-Wall Torque Comparison

## Purpose

This Ansys-independent utility compares the analytical narrow-gap Couette torque estimate with a torque value exported from Fluent. It is a post-processing utility: it does not launch Fluent, read a case file, or establish physical validity.

## Metric and acceptance rule

The comparison uses torque magnitudes because Fluent's reported sign depends on the selected wall and torque-axis convention:

    T_sim = abs(T_fluent)
    e_abs = abs(T_sim - T_analytical)
    e_rel = 100 e_abs / T_analytical

For a non-zero analytical reference, the comparison passes when:

    e_abs <= max(e_abs_limit, T_analytical * e_rel_limit / 100)

Both limits are configurable. The default relative limit is 5% and the default absolute floor is 1e-12 N m; these are software defaults, not universal engineering acceptance criteria. Select limits based on mesh, model scope, measurement uncertainty, and the intended engineering decision.

When analytical torque is zero, relative error is undefined and is returned as null. Only the absolute tolerance is used.

## Example

    from bearing_toolkit.cfd import compare_rotating_wall_torque

    result = compare_rotating_wall_torque(
        analytical_torque_nm=0.125,
        simulated_torque_nm=-0.131,
        relative_error_limit_percent=5.0,
        absolute_error_limit_nm=1e-9,
    )
    print(result.to_dict())
    print("PASS" if result.passed else "FAIL")

The simulated value is illustrative. Replace it with a Fluent report value calculated about the same axis and origin, for the rotor wall only.

## Interpretation and limitations

A passing comparison means only that the two torque magnitudes meet the configured numerical tolerance. It does not prove mesh independence, correct wall-zone selection, valid boundary conditions, correct oil properties, or physical model adequacy. The Couette reference assumes concentric cylinders, a narrow uniform gap, Newtonian oil, and a linear laminar velocity profile. Pressure-driven flow, eccentricity, end effects, thermal gradients, and other modeled physics can produce legitimate differences.
