# SPDX-License-Identifier: Apache-2.0
"""Optional PyMechanical remote-session adapter for Ansys Mechanical.

PyMechanical is imported only when a session is launched, keeping the core
package importable without an Ansys installation.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class MechanicalSessionConfig:
    """Configuration for launching a local Mechanical remote session."""

    executable_path: str | None = None
    batch: bool = True
    start_timeout_s: int = 120
    cleanup_on_exit: bool = True
    verbose_mechanical: bool = False

    def __post_init__(self) -> None:
        if self.executable_path is not None and (
            not isinstance(self.executable_path, str)
            or not self.executable_path.strip()
        ):
            raise ValueError("executable_path must be None or a non-empty string")
        if isinstance(self.start_timeout_s, bool) or not isinstance(
            self.start_timeout_s, int
        ):
            raise TypeError("start_timeout_s must be an integer")
        if self.start_timeout_s <= 0:
            raise ValueError("start_timeout_s must be positive")
        for name in ("batch", "cleanup_on_exit", "verbose_mechanical"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a boolean")


class MechanicalSession:
    """Small wrapper around a PyMechanical remote-session client."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self._closed = False

    @classmethod
    def launch(
        cls,
        config: MechanicalSessionConfig | None = None,
    ) -> MechanicalSession:
        """Launch Mechanical using the installed PyMechanical package."""
        settings = config or MechanicalSessionConfig()
        try:
            from ansys.mechanical.core import launch_mechanical
        except ImportError as exc:
            raise ImportError(
                "PyMechanical is required. Install the optional 'ansys' dependency "
                "and configure an accessible Ansys Mechanical installation."
            ) from exc

        launch_options: dict[str, Any] = {
            "batch": settings.batch,
            "start_timeout": settings.start_timeout_s,
            "cleanup_on_exit": settings.cleanup_on_exit,
            "verbose_mechanical": settings.verbose_mechanical,
        }
        if settings.executable_path is not None:
            launch_options["exec_file"] = str(Path(settings.executable_path))

        return cls(launch_mechanical(**launch_options))

    @property
    def product_information(self) -> str:
        """Return the product/version banner reported by Mechanical."""
        self._ensure_open()
        return str(self._client)

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("Mechanical session is closed")

    def run_python_script(self, script: str) -> Any:
        """Execute a Python script in the Mechanical application context."""
        self._ensure_open()
        if not isinstance(script, str) or not script.strip():
            raise ValueError("script must be a non-empty string")
        return self._client.run_python_script(script)

    def run_python_script_from_file(self, script_path: str | Path) -> Any:
        """Execute a script file inside Mechanical."""
        self._ensure_open()
        path = Path(script_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Mechanical script does not exist: {path}")
        return self._client.run_python_script_from_file(str(path))

    def add_static_structural_analysis(self) -> Any:
        """Add an empty Static Structural analysis object to the current model.

        Geometry, contacts, mesh, boundary conditions, solve, and result
        extraction are deliberately separate workflow stages.
        """
        return self.run_python_script("Model.AddStaticStructuralAnalysis()")

    def close(self) -> None:
        """Close the Mechanical process through the PyMechanical client."""
        if not self._closed:
            self._client.exit()
            self._closed = True

    def __enter__(self) -> MechanicalSession:
        self._ensure_open()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()
