from pathlib import Path

import pytest

from bearing_toolkit.simulation.ansys_mechanical import MechanicalSession
from bearing_toolkit.simulation.ansys_workflows import prepare_static_structural_model


class FakeMechanicalClient:
    def __init__(self) -> None:
        self.scripts: list[str] = []

    def run_python_script(self, script: str) -> str:
        self.scripts.append(script)
        return "preprocessing complete"


def test_static_preprocessing_builds_script(tmp_path: Path) -> None:
    geometry = tmp_path / "bearing.step"
    geometry.write_text("placeholder", encoding="utf-8")
    client = FakeMechanicalClient()
    session = MechanicalSession(client)

    result = prepare_static_structural_model(
        session, geometry, mesh_size_m=0.0015, material_name="Structural Steel"
    )

    assert result == "preprocessing complete"
    script = client.scripts[0]
    assert "GeometryImportGroup.AddGeometryImport()" in script
    assert "Model.Mesh.GenerateMesh()" in script
    assert "Model.AddStaticStructuralAnalysis()" in script
    assert "Structural Steel" in script
    assert "0.0015 [m]" in script


def test_missing_geometry_is_rejected(tmp_path: Path) -> None:
    session = MechanicalSession(FakeMechanicalClient())
    with pytest.raises(FileNotFoundError):
        prepare_static_structural_model(session, tmp_path / "missing.step", 0.001)


def test_non_step_geometry_is_rejected(tmp_path: Path) -> None:
    geometry = tmp_path / "bearing.msh"
    geometry.write_text("placeholder", encoding="utf-8")
    with pytest.raises(ValueError, match="STEP"):
        prepare_static_structural_model(MechanicalSession(FakeMechanicalClient()), geometry, 0.001)


@pytest.mark.parametrize("mesh_size", [0.0, -0.001, float("nan"), float("inf"), True])
def test_invalid_mesh_size_is_rejected(tmp_path: Path, mesh_size: float) -> None:
    geometry = tmp_path / "bearing.step"
    geometry.write_text("placeholder", encoding="utf-8")
    with pytest.raises(ValueError):
        prepare_static_structural_model(
            MechanicalSession(FakeMechanicalClient()), geometry, mesh_size
        )
