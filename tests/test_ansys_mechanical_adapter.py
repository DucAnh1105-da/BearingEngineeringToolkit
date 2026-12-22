from pathlib import Path

import pytest

from bearing_toolkit.simulation.ansys_mechanical import (
    MechanicalSession,
    MechanicalSessionConfig,
)


class FakeMechanicalClient:
    def __init__(self) -> None:
        self.scripts: list[str] = []
        self.script_files: list[str] = []
        self.exit_called = False

    def __str__(self) -> str:
        return "Fake Ansys Mechanical Session"

    def run_python_script(self, script: str) -> str:
        self.scripts.append(script)
        return "executed"

    def run_python_script_from_file(self, script_path: str) -> str:
        self.script_files.append(script_path)
        return "file executed"

    def exit(self) -> None:
        self.exit_called = True


def test_session_reports_product_information() -> None:
    session = MechanicalSession(FakeMechanicalClient())
    assert session.product_information == "Fake Ansys Mechanical Session"


def test_session_executes_script() -> None:
    client = FakeMechanicalClient()
    session = MechanicalSession(client)
    assert session.run_python_script("2 + 3") == "executed"
    assert client.scripts == ["2 + 3"]


def test_static_structural_helper_uses_mechanical_api() -> None:
    client = FakeMechanicalClient()
    session = MechanicalSession(client)
    session.add_static_structural_analysis()
    assert client.scripts == ["Model.AddStaticStructuralAnalysis()"]


def test_empty_script_is_rejected() -> None:
    session = MechanicalSession(FakeMechanicalClient())
    with pytest.raises(ValueError):
        session.run_python_script("  ")


def test_script_file_is_checked_before_execution(tmp_path: Path) -> None:
    client = FakeMechanicalClient()
    session = MechanicalSession(client)
    script = tmp_path / "model.py"
    script.write_text("Model.AddStaticStructuralAnalysis()", encoding="utf-8")
    assert session.run_python_script_from_file(script) == "file executed"
    assert client.script_files == [str(script.resolve())]


def test_missing_script_file_is_rejected(tmp_path: Path) -> None:
    session = MechanicalSession(FakeMechanicalClient())
    with pytest.raises(FileNotFoundError):
        session.run_python_script_from_file(tmp_path / "missing.py")


def test_session_config_rejects_invalid_timeout() -> None:
    with pytest.raises(ValueError):
        MechanicalSessionConfig(start_timeout_s=0)
    with pytest.raises(TypeError):
        MechanicalSessionConfig(start_timeout_s=True)


def test_close_exits_mechanical_client() -> None:
    client = FakeMechanicalClient()
    session = MechanicalSession(client)
    session.close()
    assert client.exit_called
    with pytest.raises(RuntimeError, match="closed"):
        session.run_python_script("1 + 1")


def test_context_manager_closes_session() -> None:
    client = FakeMechanicalClient()
    with MechanicalSession(client):
        pass
    assert client.exit_called
