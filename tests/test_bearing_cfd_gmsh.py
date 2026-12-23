import math
import os
from dataclasses import replace
from types import SimpleNamespace

import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry import build_bearing_cfd_layout
from bearing_toolkit.meshing import generate_bearing_cfd_mesh
from bearing_toolkit.meshing.bearing_cfd import _classify_boundary_surfaces


@pytest.fixture
def bearing() -> BearingGeometry:
    return BearingGeometry(
        "SYNTHETIC-MESH-TEST",
        "deep_groove_ball",
        0.020,
        0.050,
        0.014,
        0.035,
        0.006,
        3,
    )


def _generate(gmsh, bearing: BearingGeometry, output):
    return generate_bearing_cfd_mesh(
        build_bearing_cfd_layout(bearing),
        output,
        global_mesh_size_m=0.004,
        rolling_element_refinement_factor=0.8,
    )


def _physical_group_elements(gmsh, dimension: int, physical_tag: int):
    element_types = set()
    element_tags: list[int] = []
    entities = gmsh.model.getEntitiesForPhysicalGroup(dimension, physical_tag)
    for entity in entities:
        current_types, current_tags, _ = gmsh.model.mesh.getElements(dimension, entity)
        element_types.update(current_types)
        element_tags.extend(tag for tags in current_tags for tag in tags)
    return sorted(element_types), element_tags


def test_generates_and_reopens_a_topologically_valid_mesh(
    tmp_path, bearing: BearingGeometry
) -> None:
    gmsh = pytest.importorskip("gmsh")
    assert not gmsh.isInitialized()
    output = tmp_path / "bearing-oil.msh"

    result = _generate(gmsh, bearing, output)

    assert result.generated
    assert result.output_path == output
    assert result.cell_count > 0
    assert result.boolean_overlap_fraction == pytest.approx(0.01)
    assert result.fluid_volume_m3 > 0.0
    assert len(result.boolean_overlap_by_element_m) == bearing.rolling_element_count
    assert all(
        overlap == pytest.approx(0.00003)
        for _, overlap in result.boolean_overlap_by_element_m
    )
    assert output.is_file() and output.stat().st_size > 0
    assert not gmsh.isInitialized(), "generator must finalize a session it initialized"

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.open(str(output))
        groups = {
            gmsh.model.getPhysicalName(dimension, tag): (dimension, tag)
            for dimension, tag in gmsh.model.getPhysicalGroups()
        }
        assert set(groups) == {
            "oil-domain",
            "inner-ring-wall",
            "outer-ring-wall",
            "rolling-element-walls",
        }

        volume_dimension, volume_tag = groups["oil-domain"]
        assert volume_dimension == 3
        volume_entities = set(
            gmsh.model.getEntitiesForPhysicalGroup(volume_dimension, volume_tag)
        )
        assert volume_entities
        volume_types, volume_elements = _physical_group_elements(
            gmsh, volume_dimension, volume_tag
        )
        assert volume_types
        assert len(volume_elements) == result.cell_count
        assert all(
            gmsh.model.mesh.getElementProperties(element_type)[1] == 3
            for element_type in volume_types
        )

        boundary_entities = {
            tag
            for dimension, tag in gmsh.model.getBoundary(
                [(3, entity) for entity in volume_entities],
                combined=False,
                oriented=False,
                recursive=False,
            )
            if dimension == 2
        }
        assigned_surface_entities: set[int] = set()
        for name in ("inner-ring-wall", "outer-ring-wall", "rolling-element-walls"):
            dimension, physical_tag = groups[name]
            assert dimension == 2
            entities = set(gmsh.model.getEntitiesForPhysicalGroup(dimension, physical_tag))
            assert entities, f"physical zone {name!r} has no geometrical entities"
            assert entities <= boundary_entities
            assert not assigned_surface_entities.intersection(entities)
            assigned_surface_entities.update(entities)
            element_types, element_tags = _physical_group_elements(
                gmsh, dimension, physical_tag
            )
            assert element_types and element_tags
            assert all(
                gmsh.model.mesh.getElementProperties(element_type)[1] == 2
                for element_type in element_types
            )

        qualities = gmsh.model.mesh.getElementQualities(volume_elements, "minSICN")
        assert len(qualities) == result.cell_count
        assert all(math.isfinite(value) and 0.0 < value <= 1.0 for value in qualities)
    finally:
        gmsh.finalize()


def test_does_not_finalize_a_caller_owned_gmsh_session(
    tmp_path, bearing: BearingGeometry
) -> None:
    gmsh = pytest.importorskip("gmsh")
    assert not gmsh.isInitialized()
    gmsh.initialize()
    try:
        gmsh.model.add("caller_owned_model")
        original_models = gmsh.model.list()
        original_options = {
            "General.Terminal": gmsh.option.getNumber("General.Terminal"),
            "Mesh.MeshSizeMin": gmsh.option.getNumber("Mesh.MeshSizeMin"),
            "Mesh.MeshSizeMax": gmsh.option.getNumber("Mesh.MeshSizeMax"),
        }
        output = tmp_path / "caller-owned.msh"

        for iteration in range(2):
            result = _generate(gmsh, bearing, output.with_stem(f"caller-owned-{iteration}"))

            assert result.generated and result.output_path.is_file()
            assert gmsh.isInitialized()
            assert "caller_owned_model" in gmsh.model.list()
            assert gmsh.model.getCurrent() == "caller_owned_model"
            assert gmsh.model.list() == original_models
            assert {
                option_name: gmsh.option.getNumber(option_name)
                for option_name in original_options
            } == original_options
    finally:
        if gmsh.isInitialized():
            gmsh.finalize()


@pytest.mark.parametrize("overlap", [0.0, -0.01, 0.051, float("inf"), float("nan"), True])
def test_rejects_invalid_boolean_overlap(tmp_path, bearing: BearingGeometry, overlap) -> None:
    gmsh = pytest.importorskip("gmsh")
    from bearing_toolkit.meshing.bearing_cfd import generate_bearing_cfd_mesh

    with pytest.raises(ValueError, match="boolean_overlap_fraction"):
        generate_bearing_cfd_mesh(
            build_bearing_cfd_layout(bearing),
            tmp_path / "invalid-overlap.msh",
            global_mesh_size_m=0.004,
            boolean_overlap_fraction=overlap,
        )
    assert not gmsh.isInitialized()


@pytest.mark.parametrize("scale", [0.1, 1.0, 10.0])
@pytest.mark.parametrize("count", [3, 8, 16])
def test_default_overlap_is_dimensionally_scaled_and_meshes_across_sizes(
    tmp_path, bearing: BearingGeometry, scale: float, count: int
) -> None:
    gmsh = pytest.importorskip("gmsh")
    scaled = replace(
        bearing,
        designation=f"SCALE-{scale}-COUNT-{count}",
        bore_diameter_m=bearing.bore_diameter_m * scale,
        outside_diameter_m=bearing.outside_diameter_m * scale,
        width_m=bearing.width_m * scale,
        pitch_diameter_m=bearing.pitch_diameter_m * scale,
        rolling_element_diameter_m=bearing.rolling_element_diameter_m * scale,
        rolling_element_count=count,
    )
    layout = build_bearing_cfd_layout(scaled)
    output = tmp_path / f"scale-{scale}-count-{count}.msh"

    result = generate_bearing_cfd_mesh(layout, output, global_mesh_size_m=0.004 * scale)

    assert output.is_file() and result.cell_count > 0
    assert result.boolean_overlap_fraction == pytest.approx(0.01)
    assert len(result.boolean_overlap_by_element_m) == count
    for element, (name, overlap_m) in zip(
        layout.rolling_elements, result.boolean_overlap_by_element_m, strict=True
    ):
        assert name == element.name
        assert overlap_m == pytest.approx(element.radius_m * 0.01)
    assert math.isfinite(result.fluid_volume_m3) and result.fluid_volume_m3 > 0.0
    assert not gmsh.isInitialized()


@pytest.mark.parametrize("count", [3, 8, 16])
def test_five_percent_overlap_has_bounded_fluid_volume_effect(
    tmp_path, bearing: BearingGeometry, count: int
) -> None:
    gmsh = pytest.importorskip("gmsh")
    layout = build_bearing_cfd_layout(replace(bearing, rolling_element_count=count))
    small_overlap = generate_bearing_cfd_mesh(
        layout,
        tmp_path / f"overlap-1-count-{count}.msh",
        global_mesh_size_m=0.004,
        boolean_overlap_fraction=0.01,
    )
    large_overlap = generate_bearing_cfd_mesh(
        layout,
        tmp_path / f"overlap-5-count-{count}.msh",
        global_mesh_size_m=0.004,
        boolean_overlap_fraction=0.05,
    )

    added_volume_reduction = (
        small_overlap.fluid_volume_m3 - large_overlap.fluid_volume_m3
    ) / small_overlap.fluid_volume_m3
    assert small_overlap.fluid_volume_m3 > large_overlap.fluid_volume_m3 > 0.0
    assert added_volume_reduction < 0.05
    assert large_overlap.boolean_overlap_fraction == pytest.approx(0.05)
    assert len(large_overlap.boolean_overlap_by_element_m) == count
    for element, (name, overlap_m) in zip(
        layout.rolling_elements, large_overlap.boolean_overlap_by_element_m, strict=True
    ):
        assert name == element.name
        assert overlap_m == pytest.approx(element.radius_m * 0.05)
    assert not gmsh.isInitialized()


@pytest.mark.parametrize("element_diameter_m", [0.006, 0.0055])
def test_mesh_generation_handles_tangent_and_positive_element_clearance(
    tmp_path, bearing: BearingGeometry, element_diameter_m: float
) -> None:
    gmsh = pytest.importorskip("gmsh")
    clearance_bearing = replace(bearing, rolling_element_diameter_m=element_diameter_m)
    layout = build_bearing_cfd_layout(clearance_bearing)

    result = generate_bearing_cfd_mesh(
        layout,
        tmp_path / f"clearance-{element_diameter_m}.msh",
        global_mesh_size_m=0.004,
    )

    assert result.cell_count > 0 and result.fluid_volume_m3 > 0.0
    assert len(result.boolean_overlap_by_element_m) == clearance_bearing.rolling_element_count
    assert not gmsh.isInitialized()


def test_invalid_serialized_mesh_never_replaces_existing_output(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    output = tmp_path / "existing.msh"
    output.write_bytes(b"known-good-existing-mesh")
    original = gmsh.write

    def write_invalid_mesh(path):
        original(path)
        with open(path, "wb") as invalid:
            invalid.write(b"not a Gmsh mesh")

    monkeypatch.setattr(gmsh, "write", write_invalid_mesh)
    with pytest.raises(Exception, match="(?i)(mesh|format|file|parse|could not)"):
        _generate(gmsh, bearing, output)
    assert output.read_bytes() == b"known-good-existing-mesh"
    assert list(tmp_path.glob(".*.tmp.msh")) == []
    assert not gmsh.isInitialized()


def test_boolean_failure_finalizes_only_a_generator_owned_session(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    original_cut = gmsh.model.occ.cut

    def fail_cut(*args, **kwargs):
        raise RuntimeError("injected OCC cut failure")

    monkeypatch.setattr(gmsh.model.occ, "cut", fail_cut)
    with pytest.raises(RuntimeError, match="injected OCC cut failure"):
        _generate(gmsh, bearing, tmp_path / "boolean-failure.msh")
    assert not gmsh.isInitialized()
    monkeypatch.setattr(gmsh.model.occ, "cut", original_cut)

    gmsh.initialize()
    gmsh.model.add("caller_owned_failure_model")
    original_models = gmsh.model.list()
    monkeypatch.setattr(gmsh.model.occ, "cut", fail_cut)
    try:
        with pytest.raises(RuntimeError, match="injected OCC cut failure"):
            _generate(gmsh, bearing, tmp_path / "caller-boolean-failure.msh")
        assert gmsh.isInitialized()
        assert "caller_owned_failure_model" in gmsh.model.list()
        assert gmsh.model.getCurrent() == "caller_owned_failure_model"
        assert gmsh.model.list() == original_models
    finally:
        monkeypatch.setattr(gmsh.model.occ, "cut", original_cut)
        gmsh.finalize()


def test_finalize_failure_does_not_hide_original_generation_error(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    original_cut = gmsh.model.occ.cut

    def fail_cut(*args, **kwargs):
        raise RuntimeError("original Boolean error")

    def fail_finalize():
        raise RuntimeError("secondary finalize error")

    monkeypatch.setattr(gmsh.model.occ, "cut", fail_cut)
    monkeypatch.setattr(gmsh, "finalize", fail_finalize)
    with pytest.raises(RuntimeError, match="original Boolean error"):
        _generate(gmsh, bearing, tmp_path / "finalize-error.msh")
    monkeypatch.setattr(gmsh.model.occ, "cut", original_cut)
    monkeypatch.undo()
    if gmsh.isInitialized():
        gmsh.finalize()


def test_empty_boolean_output_is_rejected_and_session_is_finalized(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    original_cut = gmsh.model.occ.cut
    calls = 0

    def empty_rolling_cut(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            return [], [[], [], [], []]
        return original_cut(*args, **kwargs)

    monkeypatch.setattr(gmsh.model.occ, "cut", empty_rolling_cut)
    with pytest.raises(RuntimeError, match="produced no oil-domain volume"):
        _generate(gmsh, bearing, tmp_path / "empty-output.msh")
    assert calls == 2
    assert not gmsh.isInitialized()


def test_replace_failure_leaves_no_partial_output_or_temporary_mesh(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    from bearing_toolkit.meshing import bearing_cfd

    output = tmp_path / "replace-failure.msh"
    output.write_text("existing mesh remains intact", encoding="utf-8")

    def fail_replace(source, destination):
        raise OSError("injected atomic replace failure")

    monkeypatch.setattr(bearing_cfd.os, "replace", fail_replace)
    with pytest.raises(OSError, match="injected atomic replace failure"):
        _generate(gmsh, bearing, output)
    assert output.read_text(encoding="utf-8") == "existing mesh remains intact"
    assert list(tmp_path.glob(".*.tmp.msh")) == []
    assert not gmsh.isInitialized()


def test_output_replacement_respects_platform_file_locking(
    tmp_path, bearing: BearingGeometry
) -> None:
    gmsh = pytest.importorskip("gmsh")
    output = tmp_path / "locked-existing.msh"
    output.write_bytes(b"locked existing mesh")
    if os.name != "nt":
        result = _generate(gmsh, bearing, output)
        assert result.generated and output.is_file()
        assert not gmsh.isInitialized()
        return

    from ctypes import WinDLL, get_last_error, wintypes

    kernel32 = WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    locked_file = kernel32.CreateFileW(
        str(output), 0x80000000, 0, None, 3, 0x80, None
    )
    invalid_handle = wintypes.HANDLE(-1).value
    if locked_file == invalid_handle:
        raise OSError(get_last_error(), "could not lock output file")
    try:
        with pytest.raises(PermissionError):
            _generate(gmsh, bearing, output)
    finally:
        kernel32.CloseHandle(locked_file)
    assert output.read_bytes() == b"locked existing mesh"
    assert list(tmp_path.glob(".*.tmp.msh")) == []
    assert not gmsh.isInitialized()


def test_output_parent_failure_does_not_start_gmsh(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    from pathlib import Path

    def fail_mkdir(*args, **kwargs):
        raise OSError("injected output directory failure")

    monkeypatch.setattr(Path, "mkdir", fail_mkdir)
    with pytest.raises(OSError, match="injected output directory failure"):
        _generate(gmsh, bearing, tmp_path / "missing" / "bearing.msh")
    assert not gmsh.isInitialized()


def test_rejects_missing_required_wall_surfaces() -> None:
    gmsh = SimpleNamespace(model=SimpleNamespace())

    with pytest.raises(RuntimeError, match="any inner-ring wall surfaces"):
        _classify_boundary_surfaces(
            gmsh,
            set(),
            inner_radius_m=0.01,
            outer_radius_m=0.02,
            axial_start_m=0.0,
            axial_end_m=0.01,
            tolerance_m=1.0e-9,
        )


def test_rejects_ambiguous_cylinder_surface_classification() -> None:
    gmsh = SimpleNamespace(
        model=SimpleNamespace(
            getType=lambda dimension, tag: "Cylinder",
            getParametrizationBounds=lambda dimension, tag: ([0.0, 0.0], [1.0, 1.0]),
            getValue=lambda dimension, tag, parameters: [1.005, 0.0, 0.005],
        )
    )

    with pytest.raises(RuntimeError, match="expected exactly one"):
        _classify_boundary_surfaces(
            gmsh,
            {12},
            inner_radius_m=1.0,
            outer_radius_m=1.01,
            axial_start_m=0.0,
            axial_end_m=0.01,
            tolerance_m=0.01,
        )


def test_rejects_unsupported_surface_type() -> None:
    gmsh = SimpleNamespace(
        model=SimpleNamespace(getType=lambda dimension, tag: "Bezier surface")
    )

    with pytest.raises(RuntimeError, match="unsupported.*bezier surface"):
        _classify_boundary_surfaces(
            gmsh,
            {12},
            inner_radius_m=0.01,
            outer_radius_m=0.02,
            axial_start_m=0.0,
            axial_end_m=0.01,
            tolerance_m=1.0e-9,
        )


def test_gmsh_write_failure_removes_temporary_mesh_and_finalizes(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    output = tmp_path / "write-failure.msh"

    def fail_write(path):
        raise OSError("injected Gmsh write failure")

    monkeypatch.setattr(gmsh, "write", fail_write)
    with pytest.raises(OSError, match="injected Gmsh write failure"):
        _generate(gmsh, bearing, output)
    assert not output.exists()
    assert list(tmp_path.glob(".*.tmp.msh")) == []
    assert not gmsh.isInitialized()


def test_initialization_failure_does_not_call_finalize(
    tmp_path, bearing: BearingGeometry, monkeypatch
) -> None:
    gmsh = pytest.importorskip("gmsh")
    assert not gmsh.isInitialized()

    def fail_initialize():
        raise RuntimeError("injected Gmsh initialization failure")

    def unexpected_finalize():
        raise AssertionError("finalize must not run after failed initialization")

    monkeypatch.setattr(gmsh, "initialize", fail_initialize)
    monkeypatch.setattr(gmsh, "finalize", unexpected_finalize)
    with pytest.raises(RuntimeError, match="injected Gmsh initialization failure"):
        _generate(gmsh, bearing, tmp_path / "initialization-failure.msh")
    assert not gmsh.isInitialized()
