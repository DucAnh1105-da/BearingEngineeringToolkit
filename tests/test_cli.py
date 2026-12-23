import json

from bearing_toolkit import __version__
from bearing_toolkit.main import main


def test_cli_version_option(capsys) -> None:
    try:
        main(["--version"])
    except SystemExit as exc:
        assert exc.code == 0
    assert __version__ in capsys.readouterr().out


def test_cli_runs_example_workflow_and_exports_report(tmp_path, capsys) -> None:
    config = "examples/workflows/bearing_workflow.json"
    output = tmp_path / "workflow.json"

    result = main(["workflow", config, "--output", str(output)])

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert result == 0
    assert payload["report_type"] == "BearingEngineeringWorkflowReport"
    assert payload["data"]["live_cfd_run_completed"] is False
    assert "written to" in capsys.readouterr().out


def test_cli_preflight_exports_report_without_solver_start(tmp_path, capsys) -> None:
    output = tmp_path / "preflight.json"

    result = main(["preflight", "--output", str(output)])

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert result == 0
    assert payload["report_type"] == "FluentEnvironmentPreflight"
    assert "does not start Fluent" in " ".join(payload["data"]["warnings"])
    assert "written to" in capsys.readouterr().out


def test_cli_rejects_unknown_configuration_schema(tmp_path, capsys) -> None:
    config = tmp_path / "invalid.json"
    config.write_text('{"schema_version": "2.0"}', encoding="utf-8")

    result = main(["workflow", str(config)])

    assert result == 2
    assert "schema_version" in capsys.readouterr().err
