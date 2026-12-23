# SPDX-License-Identifier: Apache-2.0
"""Ansys-independent diagnostics for an installed Fluent environment."""

import platform
import shutil
import sys
from dataclasses import asdict, dataclass
from importlib.metadata import PackageNotFoundError, version
from os import environ
from pathlib import Path


@dataclass(frozen=True, slots=True)
class FluentEnvironmentPreflight:
    """Non-invasive snapshot of Python, PyFluent, executable, and license hints."""

    python_version: str
    python_executable: str
    operating_system: str
    pyfluent_installed: bool
    pyfluent_version: str | None
    fluent_executable: str | None
    fluent_executable_available: bool
    license_environment_configured: bool
    license_environment_variables: tuple[str, ...]
    ready_for_live_fluent: bool
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return JSON-compatible diagnostics without exposing license values."""
        return asdict(self)


def diagnose_fluent_environment() -> FluentEnvironmentPreflight:
    """Inspect local Fluent prerequisites without launching Fluent or checking out a license.

    The function deliberately does not connect to a solver, acquire a license,
    or execute the Fluent binary. Environment-variable names are reported but
    their potentially sensitive values are never returned.
    """
    try:
        pyfluent_version = version("ansys-fluent-core")
        pyfluent_installed = True
    except PackageNotFoundError:
        pyfluent_version = None
        pyfluent_installed = False

    configured_executable = environ.get("ANSYS_FLUENT_EXECUTABLE", "").strip()
    executable_path: str | None = None
    if configured_executable:
        candidate = Path(configured_executable).expanduser()
        if candidate.is_file():
            executable_path = str(candidate.resolve())
    if executable_path is None:
        executable_path = shutil.which("fluent") or shutil.which("fluent.exe")

    license_names = tuple(
        name
        for name in ("ANSYSLMD_LICENSE_FILE", "ANSYSLI_SERVERS", "LM_LICENSE_FILE")
        if environ.get(name, "").strip()
    )
    warnings: list[str] = []
    if not pyfluent_installed:
        warnings.append("PyFluent package ansys-fluent-core is not installed.")
    if executable_path is None:
        warnings.append(
            "Fluent executable was not found on PATH or at ANSYS_FLUENT_EXECUTABLE."
        )
    if not license_names:
        warnings.append(
            "No common Ansys license environment variable is configured; "
            "license availability was not tested."
        )
    warnings.append(
        "Preflight is non-invasive: it does not start Fluent, connect to a server, "
        "or acquire a license."
    )

    return FluentEnvironmentPreflight(
        python_version=platform.python_version(),
        python_executable=sys.executable,
        operating_system=platform.platform(),
        pyfluent_installed=pyfluent_installed,
        pyfluent_version=pyfluent_version,
        fluent_executable=executable_path,
        fluent_executable_available=executable_path is not None,
        license_environment_configured=bool(license_names),
        license_environment_variables=license_names,
        ready_for_live_fluent=(
            pyfluent_installed and executable_path is not None and bool(license_names)
        ),
        warnings=tuple(warnings),
    )
