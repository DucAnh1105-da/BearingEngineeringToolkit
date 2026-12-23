"""Write an Ansys-independent Fluent prerequisite report."""

import argparse
import json
from pathlib import Path

from bearing_toolkit.cfd import diagnose_fluent_environment


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("fluent_preflight.json"),
        help="Destination JSON report (default: fluent_preflight.json)",
    )
    args = parser.parse_args()

    report = diagnose_fluent_environment()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Python: {report.python_version}")
    print(f"PyFluent: {report.pyfluent_version or 'not installed'}")
    print(f"Fluent executable: {report.fluent_executable or 'not found'}")
    print(f"License environment configured: {report.license_environment_configured}")
    print(f"Basic prerequisites: {'READY' if report.ready_for_live_fluent else 'INCOMPLETE'}")
    print("Note: no Fluent process was launched and no license was acquired.")
    print(f"Report: {args.output.resolve()}")
    return 0 if report.ready_for_live_fluent else 2


if __name__ == "__main__":
    raise SystemExit(main())
