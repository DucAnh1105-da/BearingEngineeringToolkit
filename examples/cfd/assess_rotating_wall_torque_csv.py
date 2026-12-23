"""Import and assess a rotating-wall Fluent torque monitor CSV."""

import argparse
import json

from bearing_toolkit.cfd import load_rotating_wall_torque_csv


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="Path to the Fluent torque monitor CSV")
    parser.add_argument("--iteration-column", default="iteration")
    parser.add_argument("--torque-column", default="torque_nm")
    parser.add_argument("--window-size", type=int, default=None)
    parser.add_argument("--max-range-percent", type=float, default=2.0)
    args = parser.parse_args()

    history = load_rotating_wall_torque_csv(
        args.csv_path,
        iteration_column=args.iteration_column,
        torque_column=args.torque_column,
    )
    assessment = history.assess(
        window_size=args.window_size,
        max_relative_range_percent=args.max_range_percent,
    )
    print(json.dumps(assessment.to_dict(), indent=2))
    print("STABLE" if assessment.stable else "UNSTABLE")


if __name__ == "__main__":
    main()
