import pytest

from bearing_toolkit.simulation.ansys_fluent import (
    FluentSession,
    FluentSessionConfig,
)


class FakeFluentClient:
    def __init__(self) -> None:
        self.commands: list[str] = []
        self.exit_called = False

    def get_fluent_version(self) -> str:
        return "2026 R1"

    def is_server_healthy(self) -> bool:
        return True

    def execute_tui(self, command: str) -> str:
        self.commands.append(command)
        return "executed"

    def exit(self) -> None:
        self.exit_called = True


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
