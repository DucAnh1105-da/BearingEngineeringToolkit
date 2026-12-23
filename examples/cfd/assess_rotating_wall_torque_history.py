"""Assess an illustrative rotating-wall Fluent torque monitor history."""

from bearing_toolkit.cfd import assess_rotating_wall_torque_history


def main() -> None:
    # Replace these illustrative samples with one Fluent rotor-wall monitor.
    result = assess_rotating_wall_torque_history(
        iterations=(100, 200, 300, 400, 500, 600),
        torque_values_nm=(-0.121, -0.122, -0.1215, -0.122, -0.1218, -0.1219),
        window_size=5,
        max_relative_range_percent=2.0,
    )
    print(f"Mean torque: {result.mean_torque_nm:.6g} N m")
    print(f"Peak-to-peak range: {result.peak_to_peak_range_nm:.6g} N m")
    if result.relative_range_percent is None:
        print("Relative range: undefined (zero mean torque)")
    else:
        print(f"Relative range: {result.relative_range_percent:.3f}%")
    print(f"Assessment: {'STABLE' if result.stable else 'UNSTABLE'}")
    print(result.interpretation)


if __name__ == "__main__":
    main()
