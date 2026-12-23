# SPDX-License-Identifier: Apache-2.0
"""Optional PyFluent session adapter for Ansys Fluent."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class FluentSessionConfig:
    """Local Fluent launch configuration."""

    processor_count: int = 2

    def __post_init__(self) -> None:
        if isinstance(self.processor_count, bool) or not isinstance(
            self.processor_count, int
        ):
            raise TypeError("processor_count must be an integer")
        if self.processor_count < 1:
            raise ValueError("processor_count must be at least 1")


class FluentSession:
    """Small wrapper around a PyFluent solver session."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self._closed = False

    @classmethod
    def launch(
        cls,
        config: FluentSessionConfig | None = None,
    ) -> FluentSession:
        """Launch a local Fluent solver session using PyFluent."""
        settings = config or FluentSessionConfig()
        try:
            from ansys.fluent.core import launch_fluent
        except ImportError as exc:
            raise ImportError(
                "PyFluent is required. Install the optional 'cfd' dependency "
                "and configure an accessible Ansys Fluent installation."
            ) from exc

        client = launch_fluent(processor_count=settings.processor_count)
        return cls(client)

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("Fluent session is closed")

    @property
    def client(self) -> Any:
        """Expose the underlying PyFluent client while the session is active."""
        self._ensure_open()
        return self._client

    @property
    def product_version(self) -> str:
        """Return the Fluent version reported by the active session."""
        self._ensure_open()
        return str(self._client.get_fluent_version())

    def is_server_healthy(self) -> bool:
        """Check whether the Fluent gRPC server is healthy."""
        self._ensure_open()
        return bool(self._client.is_server_healthy())

    def read_fluent_mesh(self, mesh_path: str | Path) -> Any:
        """Read a Fluent CFF mesh or a GAMBIT Neutral volume mesh.

        Accepted inputs are Fluent CFF .msh.h5 and GAMBIT Neutral .neu.
        Gmsh-format .msh files are deliberately rejected because their
        extension and internal structure are not Fluent mesh files.
        """
        self._ensure_open()
        if not isinstance(mesh_path, (str, Path)) or not str(mesh_path).strip():
            raise ValueError("mesh_path must be a non-empty path")
        path = Path(mesh_path).expanduser().resolve()
        is_fluent_cff = path.suffixes[-2:] == [".msh", ".h5"]
        is_gambit_neutral = path.suffix.lower() == ".neu"
        if not (is_fluent_cff or is_gambit_neutral):
            raise ValueError(
                "mesh_path must be a Fluent CFF .msh.h5 or GAMBIT Neutral .neu file"
            )
        if not path.is_file():
            raise FileNotFoundError(f"Fluent mesh file does not exist: {path}")
        if is_gambit_neutral:
            return self._client.tui.file.import_.gambit(file_name=str(path))
        return self._client.settings.file.read_mesh(file_name=str(path))

    def execute_tui(self, command: str) -> Any:
        """Execute a Fluent text user interface command."""
        self._ensure_open()
        if not isinstance(command, str) or not command.strip():
            raise ValueError("command must be a non-empty string")
        return self._client.execute_tui(command)

    def close(self) -> None:
        """Close the Fluent session and release its solver process."""
        if not self._closed:
            self._client.exit()
            self._closed = True

    def __enter__(self) -> FluentSession:
        self._ensure_open()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()
