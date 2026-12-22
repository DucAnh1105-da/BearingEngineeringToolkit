from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bearing_toolkit.simulation.mesh_diagnostics import (
    FluentMeshReport,
    FluentZoneSummary,
    inspect_fluent_mesh,
    validate_fluent_pipe_mesh,
    validate_pipe_mesh_zones,
)


class FakeZonesInfo(dict):
    def __init__(self) -> None:
        super().__init__(
            fluid=SimpleNamespace(
                thread_type="Cell",
                zone_type="fluid",
                zone_id=1,
                count=1200,
            ),
            inlet=SimpleNamespace(
                thread_type="Face",
                zone_type="wall",
                zone_id=2,
                count=32,
            ),
            outlet=SimpleNamespace(
                thread_type="Face",
                zone_type="wall",
                zone_id=3,
                count=32,
            ),
            wall=SimpleNamespace(
                thread_type="Face",
                zone_type="wall",
                zone_id=4,
                count=800,
            ),
        )
        self.zone_names = tuple(self.keys())


class FakeSession:
    def __init__(self) -> None:
        zones = FakeZonesInfo()
        self.mesh_path = None
        self.mesh_check = Mock()
        self.client = SimpleNamespace(
            settings=SimpleNamespace(mesh=SimpleNamespace(check=self.mesh_check)),
            fields=SimpleNamespace(
                solution_variable_info=SimpleNamespace(
                    get_zones_info=lambda: zones
                )
            ),
        )

    @property
    def product_version(self) -> str:
        return "2026 R1"

    def read_fluent_mesh(self, mesh_path) -> None:
        self.mesh_path = mesh_path


def test_inspect_fluent_mesh_returns_zone_inventory() -> None:
    report = inspect_fluent_mesh(FakeSession())

    assert [zone.name for zone in report.cell_zones] == ["fluid"]
    assert [zone.name for zone in report.face_zones] == [
        "inlet",
        "outlet",
        "wall",
    ]
    assert report.cell_zones[0].entity_count == 1200
    assert report.face_zones[0].zone_type == "wall"
    assert report.zone_names == ("fluid", "inlet", "outlet", "wall")


def test_pipe_mesh_zone_validation_accepts_expected_zones() -> None:
    report = inspect_fluent_mesh(FakeSession())

    validate_pipe_mesh_zones(
        report,
        fluid_zone_name="fluid",
        inlet_zone_name="inlet",
        outlet_zone_name="outlet",
        wall_zone_name="wall",
    )


def test_pipe_mesh_zone_validation_rejects_missing_inlet() -> None:
    report = inspect_fluent_mesh(FakeSession())

    with pytest.raises(ValueError, match="face zone 'supply'"):
        validate_pipe_mesh_zones(
            report,
            fluid_zone_name="fluid",
            inlet_zone_name="supply",
            outlet_zone_name="outlet",
            wall_zone_name="wall",
        )


def test_pipe_mesh_zone_validation_rejects_missing_fluid_zone() -> None:
    report = inspect_fluent_mesh(FakeSession())

    with pytest.raises(ValueError, match="fluid cell zone"):
        validate_pipe_mesh_zones(
            report,
            fluid_zone_name="oil-domain",
            inlet_zone_name="inlet",
            outlet_zone_name="outlet",
            wall_zone_name="wall",
        )


def test_pipe_mesh_zone_validation_rejects_duplicate_boundary_names() -> None:
    report = inspect_fluent_mesh(FakeSession())

    with pytest.raises(ValueError, match="must be distinct"):
        validate_pipe_mesh_zones(
            report,
            fluid_zone_name="fluid",
            inlet_zone_name="inlet",
            outlet_zone_name="inlet",
            wall_zone_name="wall",
        )


def test_pipe_mesh_zone_validation_rejects_empty_required_zone() -> None:
    report = FluentMeshReport(
        cell_zones=(
            FluentZoneSummary("fluid", 1, "Cell", "fluid", 1200),
        ),
        face_zones=(
            FluentZoneSummary("inlet", 2, "Face", "wall", 32),
            FluentZoneSummary("outlet", 3, "Face", "wall", 32),
            FluentZoneSummary("wall", 4, "Face", "wall", 0),
        ),
    )

    with pytest.raises(ValueError, match="empty required zones"):
        validate_pipe_mesh_zones(
            report,
            fluid_zone_name="fluid",
            inlet_zone_name="inlet",
            outlet_zone_name="outlet",
            wall_zone_name="wall",
        )


def test_inspect_rejects_unknown_thread_type() -> None:
    class UnknownZonesInfo(dict):
        zone_names = ("mystery",)

    session = FakeSession()
    session.client.fields.solution_variable_info.get_zones_info = lambda: (
        UnknownZonesInfo(
            mystery=SimpleNamespace(
                thread_type="Other", zone_type="unknown", zone_id=5, count=1
            )
        )
    )

    with pytest.raises(RuntimeError, match="Unsupported Fluent thread type"):
        inspect_fluent_mesh(session)


def test_pipe_mesh_zone_validation_ignores_unrelated_empty_zone() -> None:
    report = FluentMeshReport(
        cell_zones=(
            FluentZoneSummary("fluid", 1, "Cell", "fluid", 1200),
            FluentZoneSummary("unused-cell", 5, "Cell", "fluid", 0),
        ),
        face_zones=(
            FluentZoneSummary("inlet", 2, "Face", "wall", 32),
            FluentZoneSummary("outlet", 3, "Face", "wall", 32),
            FluentZoneSummary("wall", 4, "Face", "wall", 800),
        ),
    )

    validate_pipe_mesh_zones(
        report,
        fluid_zone_name="fluid",
        inlet_zone_name="inlet",
        outlet_zone_name="outlet",
        wall_zone_name="wall",
    )



def test_validate_fluent_pipe_mesh_loads_and_checks_mesh(tmp_path) -> None:
    session = FakeSession()
    mesh_path = tmp_path / "pipe.msh.h5"
    mesh_path.touch()

    result = validate_fluent_pipe_mesh(session, mesh_path)

    assert session.mesh_path == mesh_path
    session.mesh_check.assert_called_once_with()
    assert result.product_version == "2026 R1"
    assert result.mesh_check_completed
    assert result.mesh_report.zone_names == ("fluid", "inlet", "outlet", "wall")


def test_validate_fluent_pipe_mesh_rejects_wrong_zone_names(tmp_path) -> None:
    session = FakeSession()
    mesh_path = tmp_path / "pipe.msh.h5"
    mesh_path.touch()

    with pytest.raises(ValueError, match="face zone 'feed'"):
        validate_fluent_pipe_mesh(session, mesh_path, inlet_zone_name="feed")
