"""Run non-destructive preflight diagnostics against a live Fluent session."""

import argparse
import json
from pathlib import Path

from bearing_toolkit.simulation import (
    FluentSession,
    FluentSessionConfig,
    inspect_fluent_environment,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mesh",
        type=Path,
        help="Optional Fluent CFF .msh.h5 or GAMBIT Neutral .neu mesh to load first",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("fluent_diagnostics.json"),
        help="Destination JSON report (default: fluent_diagnostics.json)",
    )
    parser.add_argument(
        "--processors",
        type=int,
        default=2,
        help="Fluent solver process count (default: 2)",
    )
    args = parser.parse_args()

    with FluentSession.launch(
        FluentSessionConfig(processor_count=args.processors)
    ) as session:
        if args.mesh is not None:
            session.read_fluent_mesh(args.mesh)
            session.client.settings.mesh.check()

        report = inspect_fluent_environment(session)
        payload = report.to_dict()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Fluent version: {report.product_version}")
    for check in report.checks:
        print(f"[{check.status.upper()}] {check.name}: {check.details}")
    print(f"Readiness: {'READY' if report.ready else 'NOT READY'}")
    print(f"Report: {args.output.resolve()}")
    return 0 if report.ready else 2


if __name__ == "__main__":
    raise SystemExit(main())
