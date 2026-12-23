from pathlib import Path

from bearing_toolkit.cfd import fluent_preflight


def test_preflight_reports_missing_prerequisites(monkeypatch) -> None:
    monkeypatch.setattr(fluent_preflight, "version", lambda _: (_ for _ in ()).throw(
        fluent_preflight.PackageNotFoundError
    ))
    monkeypatch.setattr(fluent_preflight.shutil, "which", lambda _: None)
    monkeypatch.delenv("ANSYS_FLUENT_EXECUTABLE", raising=False)
    for name in ("ANSYSLMD_LICENSE_FILE", "ANSYSLI_SERVERS", "LM_LICENSE_FILE"):
        monkeypatch.delenv(name, raising=False)

    report = fluent_preflight.diagnose_fluent_environment()

    assert not report.pyfluent_installed
    assert not report.fluent_executable_available
    assert not report.license_environment_configured
    assert not report.ready_for_live_fluent
    assert len(report.warnings) >= 3


def test_preflight_reports_detected_prerequisites_without_license_values(
    monkeypatch, tmp_path: Path
) -> None:
    executable = tmp_path / "fluent.exe"
    executable.write_text("placeholder", encoding="utf-8")
    monkeypatch.setattr(fluent_preflight, "version", lambda _: "0.45.1")
    monkeypatch.setattr(fluent_preflight.shutil, "which", lambda _: None)
    monkeypatch.setenv("ANSYS_FLUENT_EXECUTABLE", str(executable))
    monkeypatch.setenv("ANSYSLMD_LICENSE_FILE", "27000@license-host-secret")

    report = fluent_preflight.diagnose_fluent_environment()
    payload = str(report.to_dict())

    assert report.pyfluent_installed
    assert report.pyfluent_version == "0.45.1"
    assert report.fluent_executable == str(executable.resolve())
    assert report.license_environment_configured
    assert report.license_environment_variables == ("ANSYSLMD_LICENSE_FILE",)
    assert report.ready_for_live_fluent
    assert "license-host-secret" not in payload


def test_preflight_does_not_claim_license_was_checked(monkeypatch) -> None:
    monkeypatch.setattr(fluent_preflight, "version", lambda _: "0.45.1")
    monkeypatch.setattr(fluent_preflight.shutil, "which", lambda _: "fluent")
    monkeypatch.delenv("ANSYS_FLUENT_EXECUTABLE", raising=False)
    monkeypatch.setenv("ANSYSLI_SERVERS", "2325@server")

    report = fluent_preflight.diagnose_fluent_environment()

    assert report.ready_for_live_fluent
    assert any("does not start Fluent" in warning for warning in report.warnings)
