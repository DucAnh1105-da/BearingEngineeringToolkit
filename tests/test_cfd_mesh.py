from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bearing_toolkit.cfd import (
    CircularOilFeedPassage,
    CircularPipeMeshConfig,
    generate_circular_pipe_mesh,
    generate_circular_pipe_neutral_mesh,
)


def make_gmsh_mock(initialized: bool = False) -> SimpleNamespace:
    mesh = SimpleNamespace(
        setSize=Mock(),
        generate=Mock(),
        getNodes=Mock(return_value=(list(range(1, 11)), [], [])),
        getElements=Mock(return_value=([4], [[1, 2, 3, 4]], [[]])),
    )
    occ = SimpleNamespace(
        addCylinder=Mock(return_value=7),
        synchronize=Mock(),
    )
    model = SimpleNamespace(
        add=Mock(),
        occ=occ,
        getBoundary=Mock(return_value=[(2, 11), (2, 12), (2, 13)]),
        getBoundingBox=Mock(
            side_effect=[
                (0, 0, 0, 1, 1, 0),
                (0, 0, 0.5, 1, 1, 0.5),
                (0, 0, 0, 1, 1, 0.5),
            ]
        ),
        addPhysicalGroup=Mock(side_effect=[1, 2, 3, 4]),
        setPhysicalName=Mock(),
        getEntities=Mock(return_value=[(0, 1), (0, 2)]),
        mesh=mesh,
    )
    return SimpleNamespace(
        isInitialized=Mock(return_value=initialized),
        initialize=Mock(),
        finalize=Mock(),
        model=model,
        option=SimpleNamespace(setNumber=Mock()),
        write=Mock(),
    )


@pytest.fixture
def config() -> CircularPipeMeshConfig:
    return CircularPipeMeshConfig(
        passage=CircularOilFeedPassage(diameter_m=0.01, length_m=0.5),
        target_size_m=0.002,
    )


def test_mesh_generation_creates_physical_groups(
    config: CircularPipeMeshConfig, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmsh = make_gmsh_mock()
    monkeypatch.setitem(__import__("sys").modules, "gmsh", gmsh)
    output = tmp_path / "pipe.msh"

    result = generate_circular_pipe_mesh(config, output)

    assert result.output_path == str(output.resolve())
    assert result.node_count == 10
    assert result.volume_element_count == 4
    assert result.inlet_surface_count == 1
    assert result.outlet_surface_count == 1
    assert result.wall_surface_count == 1
    assert gmsh.initialize.call_count == 1
    assert gmsh.finalize.call_count == 1
    assert gmsh.write.call_args.args == (str(output.resolve()),)
    assert gmsh.model.setPhysicalName.call_count == 4


def test_existing_gmsh_session_is_not_finalized(
    config: CircularPipeMeshConfig, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmsh = make_gmsh_mock(initialized=True)
    monkeypatch.setitem(__import__("sys").modules, "gmsh", gmsh)

    generate_circular_pipe_mesh(config, tmp_path / "pipe.msh")

    gmsh.initialize.assert_not_called()
    gmsh.finalize.assert_not_called()


@pytest.mark.parametrize("path", ["", "pipe.vtk", "pipe"])
def test_invalid_output_path_is_rejected(
    config: CircularPipeMeshConfig, path: str
) -> None:
    with pytest.raises(ValueError):
        generate_circular_pipe_mesh(config, path)


def test_missing_gmsh_dependency_has_actionable_error(
    config: CircularPipeMeshConfig,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(__import__("sys").modules, "gmsh", None)
    with pytest.raises(ImportError, match="cfd-mesh"):
        generate_circular_pipe_mesh(config, tmp_path / "pipe.msh")


def test_missing_physical_surface_is_rejected(
    config: CircularPipeMeshConfig, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmsh = make_gmsh_mock()
    gmsh.model.getBoundingBox = Mock(
        side_effect=[
            (0, 0, 0, 1, 1, 0),
            (0, 0, 0.5, 1, 1, 0.5),
            (0, 0, 0.5, 1, 1, 0.5),
        ]
    )
    monkeypatch.setitem(__import__("sys").modules, "gmsh", gmsh)
    gmsh.model.getBoundary.return_value = [(2, 11), (2, 12), (2, 13)]
    with pytest.raises(RuntimeError, match="identify all"):
        generate_circular_pipe_mesh(config, tmp_path / "pipe.msh")


def test_neutral_mesh_generation_uses_gambit_extension(
    config: CircularPipeMeshConfig, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmsh = make_gmsh_mock()
    monkeypatch.setitem(__import__("sys").modules, "gmsh", gmsh)
    output = tmp_path / "pipe.neu"

    result = generate_circular_pipe_neutral_mesh(config, output)

    assert result.output_path == str(output.resolve())
    assert gmsh.write.call_args.args == (str(output.resolve()),)
    assert gmsh.model.setPhysicalName.call_count == 4


def test_gmsh_neutral_export_contains_named_volume_and_boundaries(
    tmp_path,
) -> None:
    try:
        import gmsh  # noqa: F401
    except (ImportError, OSError) as exc:
        pytest.skip(f"Gmsh runtime is unavailable: {exc}")

    output = tmp_path / "pipe.neu"
    result = generate_circular_pipe_neutral_mesh(
        CircularPipeMeshConfig(
            passage=CircularOilFeedPassage(diameter_m=0.01, length_m=0.1),
            target_size_m=0.004,
        ),
        output,
    )

    neutral_text = output.read_text(encoding="utf-8", errors="replace")
    assert result.volume_element_count > 0
    assert "ELEMENT GROUP" in neutral_text
    assert "BOUNDARY CONDITIONS" in neutral_text
    for zone_name in ("fluid", "inlet", "outlet", "wall"):
        assert zone_name in neutral_text



def test_neutral_mesh_generator_rejects_gmsh_msh_extension(
    config: CircularPipeMeshConfig,
) -> None:
    with pytest.raises(ValueError, match=".neu"):
        generate_circular_pipe_neutral_mesh(config, "pipe.msh")
