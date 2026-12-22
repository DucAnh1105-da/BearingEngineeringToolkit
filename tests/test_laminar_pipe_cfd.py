from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bearing_toolkit.cfd import CircularOilFeedPassage, LubricantProperties
from bearing_toolkit.simulation.laminar_pipe import (
    LaminarPipeCaseConfig,
    run_laminar_pipe_case,
)


class FakeZoneInventory(dict):
    def __init__(self) -> None:
        super().__init__(
            fluid=SimpleNamespace(
                thread_type="Cell", zone_type="fluid", zone_id=1, count=1200
            ),
            inlet=SimpleNamespace(
                thread_type="Face", zone_type="wall", zone_id=2, count=32
            ),
            outlet=SimpleNamespace(
                thread_type="Face", zone_type="wall", zone_id=3, count=32
            ),
            wall=SimpleNamespace(
                thread_type="Face", zone_type="wall", zone_id=4, count=800
            ),
        )
        self.zone_names = tuple(self.keys())


class FakeSession:
    def __init__(self, inlet_pressure: float = 100.0, outlet_pressure: float = 0.0):
        self.mesh_path: str | Path | None = None
        self.materials: dict[str, dict] = {}
        self.zone_type_calls: list[dict] = []
        self.material_name: str | None = None
        self.inlet_velocity: float | None = None
        self.outlet_pressure: float | None = None
        self.iterations: int | None = None
        self.laminar_model: str | None = None

        def set_material(name: str) -> None:
            self.material_name = name

        def set_velocity(value: float) -> None:
            self.inlet_velocity = value

        def set_outlet_pressure(value: float) -> None:
            self.outlet_pressure = value

        fluid_zone = SimpleNamespace(
            general=SimpleNamespace(
                material=SimpleNamespace(set_state=set_material)
            )
        )

        class FluidZones(dict):
            def get_object_names(self) -> list[str]:
                return list(self.keys())

        fluid_zones = FluidZones(fluid=fluid_zone)
        inlet = SimpleNamespace(
            momentum=SimpleNamespace(
                velocity_magnitude=SimpleNamespace(
                    value=SimpleNamespace(set_state=set_velocity)
                )
            )
        )
        outlet = SimpleNamespace(
            momentum=SimpleNamespace(
                gauge_pressure=SimpleNamespace(
                    value=SimpleNamespace(set_state=set_outlet_pressure)
                )
            )
        )
        viscous = SimpleNamespace(
            model=SimpleNamespace(
                set_state=lambda value: setattr(self, "laminar_model", value)
            )
        )
        material_collection = self

        class Materials:
            def __setitem__(inner_self, key: str, value: dict) -> None:
                material_collection.materials[key] = value

        class BoundaryConditions:
            velocity_inlet = {"inlet": inlet}
            pressure_outlet = {"outlet": outlet}

            def set_zone_type(inner_self, **kwargs) -> None:
                self.zone_type_calls.append(kwargs)

        self.zone_inventory = FakeZoneInventory()
        self.client = SimpleNamespace(
            settings=SimpleNamespace(
                mesh=SimpleNamespace(check=Mock()),
                setup=SimpleNamespace(
                    cell_zone_conditions=SimpleNamespace(fluid=fluid_zones),
                    boundary_conditions=BoundaryConditions(),
                    materials=SimpleNamespace(fluid=Materials()),
                    models=SimpleNamespace(
                        child_names=["viscous"], viscous=viscous
                    ),
                ),
                solution=SimpleNamespace(
                    report_definitions=SimpleNamespace(surface={}),
                    initialization=SimpleNamespace(
                        hybrid_initialize=Mock()
                    ),
                    run_calculation=SimpleNamespace(
                        iterate=lambda **kwargs: setattr(
                            self, "iterations", kwargs["iter_count"]
                        )
                    ),
                ),
            ),
            monitors=SimpleNamespace(
                get_monitor_set_names=lambda: ["residual"],
                get_monitor_set_data=lambda monitor_set_name: (
                    [0, 1, 2],
                    {
                        "continuity": [1.0, 0.1, 0.01],
                        "x-velocity": [1.0, 0.2, 0.02],
                        "y-velocity": [1.0, 0.3, 0.03],
                        "z-velocity": [1.0, 0.4, 0.04],
                    },
                ),
            ),
            fields=SimpleNamespace(
                solution_variable_info=SimpleNamespace(
                    get_zones_info=lambda: self.zone_inventory
                ),
                reduction=SimpleNamespace(
                    area_average=Mock(
                        side_effect=[inlet_pressure, outlet_pressure]
                    )
                )
            ),
        )

    def read_fluent_mesh(self, mesh_path: str | Path) -> None:
        self.mesh_path = mesh_path


@pytest.fixture
def case_config() -> LaminarPipeCaseConfig:
    return LaminarPipeCaseConfig(
        passage=CircularOilFeedPassage(diameter_m=0.01, length_m=0.5),
        lubricant=LubricantProperties(
            "Reference oil", 860.0, 0.046, 1900.0, 0.13
        ),
        volumetric_flow_rate_m3_s=1.0e-6,
        iterations=250,
    )


def test_pipe_case_configures_and_solves(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession(inlet_pressure=100.0, outlet_pressure=0.0)
    mesh_path = tmp_path / "pipe.msh.h5"

    result = run_laminar_pipe_case(session, mesh_path, case_config)

    assert session.mesh_path == mesh_path
    assert session.client.settings.mesh.check.call_count == 1
    assert session.laminar_model == "laminar"
    assert session.material_name == "bearing-oil"
    assert session.inlet_velocity == pytest.approx(0.0127323954)
    assert session.outlet_pressure == 0.0
    assert session.iterations == 250
    definitions = session.client.settings.solution.report_definitions.surface
    assert set(definitions) == {
        "pressure-inlet",
        "pressure-outlet",
        "mass-flow-inlet",
        "mass-flow-outlet",
    }
    assert len(session.zone_type_calls) == 3
    assert result.cfd_pressure_drop_pa == pytest.approx(100.0)
    assert result.analytical_pressure_drop_pa == pytest.approx(93.7, rel=1e-3)
    assert result.relative_error_percent > 0.0
    assert result.reynolds_number < 2300.0
    assert result.residual_iterations == 2
    assert dict(result.final_residuals) == {
        "continuity": 0.01,
        "x-velocity": 0.02,
        "y-velocity": 0.03,
        "z-velocity": 0.04,
    }


def test_case_assigns_all_lubricant_properties(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession()
    run_laminar_pipe_case(session, tmp_path / "pipe.msh.h5", case_config)

    oil = session.materials["bearing-oil"]
    assert oil["density"]["value"] == 860.0
    assert oil["viscosity"]["value"] == 0.046
    assert oil["specific_heat"]["value"] == 1900.0
    assert oil["thermal_conductivity"]["value"] == 0.13


def test_missing_fluid_zone_is_reported(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession()
    session.zone_inventory.pop("fluid")
    session.zone_inventory.zone_names = tuple(session.zone_inventory.keys())
    with pytest.raises(ValueError, match="fluid cell zone"):
        run_laminar_pipe_case(session, tmp_path / "pipe.msh.h5", case_config)


@pytest.mark.parametrize("flow_rate", [0.0, -1.0, float("inf"), float("nan"), True])
def test_case_rejects_invalid_flow_rate(flow_rate: float) -> None:
    with pytest.raises(ValueError):
        LaminarPipeCaseConfig(
            passage=CircularOilFeedPassage(0.01, 0.5),
            lubricant=LubricantProperties("Oil", 860.0, 0.046, 1900.0, 0.13),
            volumetric_flow_rate_m3_s=flow_rate,
        )


@pytest.mark.parametrize("iterations", [0, -1, True])
def test_case_rejects_invalid_iteration_count(iterations: int) -> None:
    with pytest.raises((TypeError, ValueError)):
        LaminarPipeCaseConfig(
            passage=CircularOilFeedPassage(0.01, 0.5),
            lubricant=LubricantProperties("Oil", 860.0, 0.046, 1900.0, 0.13),
            volumetric_flow_rate_m3_s=1.0e-6,
            iterations=iterations,
        )


def test_case_rejects_non_boolean_monitor_flag() -> None:
    with pytest.raises(TypeError, match="create_report_monitors"):
        LaminarPipeCaseConfig(
            passage=CircularOilFeedPassage(0.01, 0.5),
            lubricant=LubricantProperties("Oil", 860.0, 0.046, 1900.0, 0.13),
            volumetric_flow_rate_m3_s=1.0e-6,
            create_report_monitors=1,
        )


def test_case_rejects_wrong_config(tmp_path: Path) -> None:
    with pytest.raises(TypeError):
        run_laminar_pipe_case(FakeSession(), tmp_path / "pipe.msh.h5", None)



@pytest.mark.parametrize(
    ("inlet_pressure", "outlet_pressure"),
    [(float("nan"), 0.0), (100.0, float("inf"))],
)
def test_case_rejects_non_finite_fluent_pressure(
    case_config: LaminarPipeCaseConfig,
    tmp_path: Path,
    inlet_pressure: float,
    outlet_pressure: float,
) -> None:
    session = FakeSession(
        inlet_pressure=inlet_pressure,
        outlet_pressure=outlet_pressure,
    )
    with pytest.raises(RuntimeError, match="non-finite"):
        run_laminar_pipe_case(
            session, tmp_path / "pipe.msh.h5", case_config
        )


@pytest.mark.parametrize(
    ("inlet_pressure", "outlet_pressure"),
    [(0.0, 100.0), (100.0, 100.0)],
)
def test_case_rejects_non_positive_pressure_drop(
    case_config: LaminarPipeCaseConfig,
    tmp_path: Path,
    inlet_pressure: float,
    outlet_pressure: float,
) -> None:
    session = FakeSession(
        inlet_pressure=inlet_pressure,
        outlet_pressure=outlet_pressure,
    )
    with pytest.raises(RuntimeError, match="non-positive pressure drop"):
        run_laminar_pipe_case(
            session, tmp_path / "pipe.msh.h5", case_config
        )



def test_case_rejects_missing_residual_monitor(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession()
    session.client.monitors.get_monitor_set_names = lambda: []
    with pytest.raises(RuntimeError, match="residual monitor is unavailable"):
        run_laminar_pipe_case(
            session, tmp_path / "pipe.msh.h5", case_config
        )


def test_case_rejects_empty_residual_data(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession()
    session.client.monitors.get_monitor_set_data = lambda monitor_set_name: (
        [],
        {},
    )
    with pytest.raises(RuntimeError, match="no iteration data"):
        run_laminar_pipe_case(
            session, tmp_path / "pipe.msh.h5", case_config
        )


def test_case_rejects_invalid_residual_values(
    case_config: LaminarPipeCaseConfig, tmp_path: Path
) -> None:
    session = FakeSession()
    session.client.monitors.get_monitor_set_data = lambda monitor_set_name: (
        [1],
        {"continuity": [float("nan")]},
    )
    with pytest.raises(RuntimeError, match="invalid final value"):
        run_laminar_pipe_case(
            session, tmp_path / "pipe.msh.h5", case_config
        )
