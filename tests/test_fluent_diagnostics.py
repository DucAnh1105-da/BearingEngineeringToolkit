from types import SimpleNamespace
from unittest.mock import Mock

from bearing_toolkit.simulation.fluent_diagnostics import (
    inspect_fluent_environment,
)


class FakeZones(dict):
    zone_names = ("fluid", "inlet", "outlet", "wall")

    def __init__(self):
        super().__init__(
            fluid=SimpleNamespace(
                thread_type="Cell", zone_type="fluid", zone_id=1, count=120
            ),
            inlet=SimpleNamespace(
                thread_type="Face", zone_type="velocity-inlet", zone_id=2, count=12
            ),
            outlet=SimpleNamespace(
                thread_type="Face", zone_type="pressure-outlet", zone_id=3, count=12
            ),
            wall=SimpleNamespace(
                thread_type="Face", zone_type="wall", zone_id=4, count=80
            ),
        )


class FakeSession:
    product_version = "2026 R1"

    def __init__(self, *, healthy=True, missing_monitor=False):
        self.healthy = healthy
        definitions = {
            "pressure-inlet": {},
            "pressure-outlet": {},
            "mass-flow-inlet": {},
            "mass-flow-outlet": {},
        }
        monitor_names = [
            "residual",
            "pressure-inlet-rplot",
            "pressure-outlet-rplot",
            "mass-flow-inlet-rplot",
            "mass-flow-outlet-rplot",
        ]
        if missing_monitor:
            monitor_names.remove("pressure-outlet-rplot")
        self.client = SimpleNamespace(
            fields=SimpleNamespace(
                solution_variable_info=SimpleNamespace(
                    get_zones_info=lambda: FakeZones()
                )
            ),
            settings=SimpleNamespace(
                solution=SimpleNamespace(
                    report_definitions=SimpleNamespace(surface=definitions)
                )
            ),
            monitors=SimpleNamespace(
                get_monitor_set_names=lambda: monitor_names
            ),
        )

    def is_server_healthy(self):
        return self.healthy


def test_live_fluent_preflight_reports_all_checks_passed():
    report = inspect_fluent_environment(FakeSession())
    assert report.ready
    assert report.product_version == "2026 R1"
    assert {check.name for check in report.checks} == {
        "product_version",
        "grpc_server",
        "cell_zones",
        "face_zones",
        "zone_entity_counts",
        "report_definitions",
        "monitor_sets",
    }
    assert all(check.status == "passed" for check in report.checks)
    assert report.to_dict()["ready"] is True


def test_live_fluent_preflight_flags_missing_monitor():
    report = inspect_fluent_environment(FakeSession(missing_monitor=True))
    monitor_check = next(
        check for check in report.checks if check.name == "monitor_sets"
    )
    assert not report.ready
    assert monitor_check.status == "failed"
    assert "pressure-outlet-rplot" in monitor_check.details


def test_live_fluent_preflight_flags_unhealthy_server():
    report = inspect_fluent_environment(FakeSession(healthy=False))
    server_check = next(
        check for check in report.checks if check.name == "grpc_server"
    )
    assert not report.ready
    assert server_check.status == "failed"


def test_live_fluent_preflight_can_customize_required_objects():
    report = inspect_fluent_environment(
        FakeSession(),
        required_cell_zones=("fluid",),
        required_face_zones=("inlet", "outlet"),
        required_report_definitions=("pressure-inlet",),
        required_monitor_sets=("residual",),
    )
    assert report.ready


def test_live_fluent_preflight_captures_mesh_api_errors():
    session = FakeSession()
    session.client.fields.solution_variable_info.get_zones_info = Mock(
        side_effect=RuntimeError("mesh data unavailable")
    )
    report = inspect_fluent_environment(session)
    mesh_check = next(
        check for check in report.checks if check.name == "mesh_inventory"
    )
    assert not report.ready
    assert mesh_check.status == "failed"
    assert "mesh data unavailable" in mesh_check.details
