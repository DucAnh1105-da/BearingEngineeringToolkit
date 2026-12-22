from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)


class FakeFluentClient:
    def __init__(self) -> None:
        self.commands: list[str] = []
        self.exit_called = False
        self.settings = SimpleNamespace(
            file=SimpleNamespace(read_mesh=Mock(return_value="mesh-loaded"))
        )
        self.tui = SimpleNamespace(
            file=SimpleNamespace(
                import_=SimpleNamespace(
                    gambit=Mock(return_value="gambit-mesh-loaded")
                )
            )
        )

    def get_fluent_version(self) -> str:
        return "2026 R1"

    def is_server_healthy(self) -> bool:
        return True

    def execute_tui(self, command: str) -> str:
        self.commands.append(command)
        return "executed"

    def exit(self) -> None:
        self.exit_called = True


def test_fluent_client_is_exposed_while_session_is_open() -> None:
    client = FakeFluentClient()
    session = FluentSession(client)
    assert session.client is client
    session.close()
    with pytest.raises(RuntimeError, match="closed"):
        _ = session.client


def test_fluent_version_and_health() -> None:
    session = FluentSession(FakeFluentClient())
    assert session.product_version == "2026 R1"
    assert session.is_server_healthy()


def test_tui_command_is_forwarded() -> None:
    client = FakeFluentClient()
    session = FluentSession(client)
    assert session.execute_tui("/report/system/proc-stats") == "executed"
    assert client.commands == ["/report/system/proc-stats"]


def test_empty_tui_command_is_rejected() -> None:
    with pytest.raises(ValueError):
        FluentSession(FakeFluentClient()).execute_tui(" ")


def test_fluent_cff_mesh_is_read(tmp_path: Path) -> None:
    mesh_path = tmp_path / "pipe.msh.h5"
    mesh_path.touch()
    client = FakeFluentClient()
    session = FluentSession(client)

    assert session.read_fluent_mesh(mesh_path) == "mesh-loaded"
    client.settings.file.read_mesh.assert_called_once_with(
        file_name=str(mesh_path.resolve())
    )


def test_gambit_neutral_mesh_is_read(tmp_path: Path) -> None:
    mesh_path = tmp_path / "pipe.neu"
    mesh_path.touch()
    client = FakeFluentClient()
    session = FluentSession(client)

    assert session.read_fluent_mesh(mesh_path) == "gambit-mesh-loaded"
    client.tui.file.import_.gambit.assert_called_once_with(
        file_name=str(mesh_path.resolve())
    )
    client.settings.file.read_mesh.assert_not_called()


@pytest.mark.parametrize("suffix", ["pipe.msh", "pipe.msh.gz", "pipe.cgns"])
def test_unsupported_mesh_formats_are_rejected(suffix: str, tmp_path: Path) -> None:
    mesh_path = tmp_path / suffix
    mesh_path.touch()
    with pytest.raises(ValueError, match="GAMBIT Neutral"):
        FluentSession(FakeFluentClient()).read_fluent_mesh(mesh_path)


def test_missing_fluent_mesh_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="does not exist"):
        FluentSession(FakeFluentClient()).read_fluent_mesh(
            tmp_path / "missing.msh.h5"
        )


def test_reading_mesh_after_close_is_rejected(tmp_path: Path) -> None:
    mesh_path = tmp_path / "pipe.msh.h5"
    mesh_path.touch()
    session = FluentSession(FakeFluentClient())
    session.close()
    with pytest.raises(RuntimeError, match="closed"):
        session.read_fluent_mesh(mesh_path)


def test_session_closes_client() -> None:
    client = FakeFluentClient()
    session = FluentSession(client)
    session.close()
    assert client.exit_called
    with pytest.raises(RuntimeError, match="closed"):
        session.is_server_healthy()


def test_context_manager_closes_client() -> None:
    client = FakeFluentClient()
    with FluentSession(client):
        pass
    assert client.exit_called


def test_invalid_processor_count_is_rejected() -> None:
    with pytest.raises(ValueError):
        FluentSessionConfig(processor_count=0)
    with pytest.raises(TypeError):
        FluentSessionConfig(processor_count=True)
