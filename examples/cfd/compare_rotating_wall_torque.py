"""Compare an illustrative Fluent torque value with a Couette baseline."""
from bearing_toolkit.cfd import compare_rotating_wall_torque


def main() -> None:
    # Replace this illustrative Fluent value with a rotor-wall report result.
    result = compare_rotating_wall_torque(
        analytical_torque_nm=0.125,
        simulated_torque_nm=-0.131,
        relative_error_limit_percent=5.0,
        absolute_error_limit_nm=1.0e-9,
    )
    print(f"Absolute error: {result.absolute_error_nm:.6g} N m")
    if result.relative_error_percent is None:
        print("Relative error: undefined (zero analytical reference)")
    else:
        print(f"Relative error: {result.relative_error_percent:.3f}%")
    print(f"Assessment: {'PASS' if result.passed else 'FAIL'}")
    print(result.interpretation)


if __name__ == "__main__":
    main()
