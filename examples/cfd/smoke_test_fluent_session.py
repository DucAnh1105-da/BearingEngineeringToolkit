"""Launch a short-lived local Fluent session and verify its health.

This is an environment smoke test only: it does not read a mesh, configure a
case, initialize the solver, or run iterations.

Usage:
    python examples/cfd/smoke_test_fluent_session.py
    python examples/cfd/smoke_test_fluent_session.py --cores 1
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from bearing_toolkit.cfd.fluent_preflight import diagnose_fluent_environment
from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)


def _json_default(value: Any) -> str:
    """Convert unexpected diagnostic values to printable strings."""
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cores",
        type=int,
        default=1,
        help="Fluent solver process count for this lightweight smoke test",
    )
    args = parser.parse_args()

    if args.cores < 1:
        parser.error("--cores must be at least 1")

    preflight = diagnose_fluent_environment()
    print(
        json.dumps(
            {"stage": "preflight", **preflight.to_dict()},
            indent=2,
            sort_keys=True,
            default=_json_default,
        )
    )

    if not preflight.pyfluent_installed:
        print("RESULT: BLOCKED — install the optional cfd dependency.", file=sys.stderr)
        return 2
    if not preflight.fluent_executable_available:
        print(
            "RESULT: BLOCKED — configure Fluent on PATH or set "
            "ANSYS_FLUENT_EXECUTABLE.",
            file=sys.stderr,
        )
        return 2

    if not preflight.license_environment_configured:
        print(
            "WARNING: no common Ansys license environment variable was detected. "
            "Fluent may still use a site-managed license configuration; the "
            "launch attempt below is the decisive check.",
            file=sys.stderr,
        )

    session: FluentSession | None = None
    try:
        session = FluentSession.launch(
            FluentSessionConfig(processor_count=args.cores)
        )
        fluent_version = session.product_version
        healthy = session.is_server_healthy()
        result = {
            "stage": "session",
            "pyfluent_version": preflight.pyfluent_version,
            "fluent_version": fluent_version,
            "server_healthy": healthy,
            "processor_count": args.cores,
            "solver_iterations_run": 0,
        }
        print(json.dumps(result, indent=2, sort_keys=True))
        if not healthy:
            print("RESULT: FAIL — Fluent session started but is not healthy.")
            return 1
        print("RESULT: PASS — Fluent launched, reported its version, and is healthy.")
        return 0
    except Exception as exc:  # noqa: BLE001 - preserve the external solver error
        print(
            json.dumps(
                {
                    "stage": "session",
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "result": "FAIL",
                },
                indent=2,
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 1
    finally:
        if session is not None:
            try:
                session.close()
                print("Fluent session closed.")
            except Exception as exc:  # noqa: BLE001 - report cleanup failures
                print(
                    f"WARNING: Fluent session cleanup failed: "
                    f"{type(exc).__name__}: {exc}",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    raise SystemExit(main())
