import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry import build_bearing_cfd_layout
from bearing_toolkit.meshing import prepare_bearing_cfd_mesh


@pytest.fixture
def layout():
    bearing = BearingGeometry(
        "SYNTHETIC-BEARING",
        "deep_groove_ball",
        0.020,
        0.050,
        0.014,
        0.035,
        0.006,
        8,
    )
    return build_bearing_cfd_layout(bearing)


def test_mesh_plan_preserves_zone_names_and_refines_rolling_elements(layout) -> None:
    plan = prepare_bearing_cfd_mesh(
        layout,
        "mesh/bearing.msh",
        global_mesh_size_m=0.001,
        rolling_element_refinement_factor=0.4,
    )

    sizes = dict(plan.mesh_size_by_zone_m)
    assert plan.output_path.name == "bearing.msh"
    assert not plan.generated
    assert plan.physical_zone_names == tuple(zone.name for zone in layout.boundary_zones.zones)
    assert sizes["rolling-element-walls"] == pytest.approx(0.0004)
    assert sizes["oil-domain"] == pytest.approx(0.001)


@pytest.mark.parametrize(
    "factor", [0.0, -0.1, 1.1, float("inf"), True]
)
def test_rejects_invalid_rolling_element_refinement(layout, factor) -> None:
    with pytest.raises(ValueError, match="rolling_element_wall"):
        prepare_bearing_cfd_mesh(
            layout,
            "bearing.msh",
            global_mesh_size_m=0.001,
            rolling_element_refinement_factor=factor,
        )


@pytest.mark.parametrize("size", [0.0, -0.1, float("nan"), True])
def test_rejects_invalid_global_mesh_size(layout, size) -> None:
    with pytest.raises(ValueError, match="global_mesh_size_m"):
        prepare_bearing_cfd_mesh(layout, "bearing.msh", global_mesh_size_m=size)


def test_rejects_non_msh_output_path(layout) -> None:
    with pytest.raises(ValueError, match=".msh"):
        prepare_bearing_cfd_mesh(layout, "bearing.neu", global_mesh_size_m=0.001)
