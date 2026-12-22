from types import SimpleNamespace

import pytest

from bearing_toolkit.simulation.fluent_monitors import (
    configure_laminar_pipe_monitors,
)


def test_creates_pressure_and_mass_flow_report_definitions() -> None:
    surface = {}
    settings = SimpleNamespace(
        solution=SimpleNamespace(
            report_definitions=SimpleNamespace(surface=surface)
        )
    )

    setup = configure_laminar_pipe_monitors(
        settings, inlet_zone_name="pipe-in", outlet_zone_name="pipe-out"
    )

    assert set(surface) == {
        "pressure-inlet",
        "pressure-outlet",
        "mass-flow-inlet",
        "mass-flow-outlet",
    }
    assert surface["pressure-inlet"] == {
        "report_type": "surface-areaavg",
        "field": "static-pressure",
        "surface_names": ["pipe-in"],
        "create_report_file": True,
        "create_report_plot": True,
    }
    assert surface["pressure-outlet"]["surface_names"] == ["pipe-out"]
    assert surface["mass-flow-inlet"]["report_type"] == "surface-massflowrate"
    assert "field" not in surface["mass-flow-outlet"]
    assert setup.pressure_inlet_monitor == "pressure-inlet-rplot"
    assert setup.mass_flow_outlet_monitor == "mass-flow-outlet-rplot"
    assert setup.residual_monitor == "residual"


@pytest.mark.parametrize(
    ("inlet", "outlet"),
    [("", "outlet"), ("inlet", " "), ("same", "same")],
)
def test_rejects_invalid_zone_names(inlet: str, outlet: str) -> None:
    settings = SimpleNamespace(
        solution=SimpleNamespace(
            report_definitions=SimpleNamespace(surface={})
        )
    )
    with pytest.raises(ValueError):
        configure_laminar_pipe_monitors(
            settings, inlet_zone_name=inlet, outlet_zone_name=outlet
        )


def test_rejects_incompatible_settings_tree() -> None:
    with pytest.raises(TypeError, match="report_definitions.surface"):
        configure_laminar_pipe_monitors(SimpleNamespace())
