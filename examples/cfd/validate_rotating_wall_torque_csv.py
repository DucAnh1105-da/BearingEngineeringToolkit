"""Validate a Fluent torque monitor CSV against a Couette analytical estimate."""

import argparse
import json

from bearing_toolkit.simulation.export import export_simulation_report

from bearing_toolkit.cfd import (
    load_rotating_wall_torque_csv,
    validate_rotating_wall_torque_csv,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path")
    parser.add_argument("--analytical-torque-nm", type=float, required=True)
    parser.add_argument("--iteration-column", default="iteration")
    parser.add_argument("--torque-column", default="torque_nm")
    parser.add_argument("--window-size", type=int, default=None)
    parser.add_argument("--max-range-percent", type=float, default=2.0)
    parser.add_argument("--relative-error-limit-percent", type=float, default=5.0)
    parser.add_argument("--absolute-error-limit-nm", type=float, default=1.0e-12)
    parser.add_argument("--output", help="Optional .json or .csv report destination")
    args = parser.parse_args()

    history = load_rotating_wall_torque_csv(
        args.csv_path,
        iteration_column=args.iteration_column,
        torque_column=args.torque_column,
    )
    report = validate_rotating_wall_torque_csv(
        history,
        args.analytical_torque_nm,
        window_size=args.window_size,
        max_relative_range_percent=args.max_range_percent,
        relative_error_limit_percent=args.relative_error_limit_percent,
        absolute_error_limit_nm=args.absolute_error_limit_nm,
    )
    print(json.dumps(report.to_dict(), indent=2))
    if args.output:
        destination = export_simulation_report(report, args.output)
        print(f"Report saved to: {destination}")
    print("ACCEPTED" if report.passed else "NOT ACCEPTED")


if __name__ == "__main__":
    main()
