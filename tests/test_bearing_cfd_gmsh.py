import pytest

from bearing_toolkit.core.bearing import BearingGeometry
from bearing_toolkit.geometry import build_bearing_cfd_layout
from bearing_toolkit.meshing import generate_bearing_cfd_mesh


def test_generates_named_bearing_oil_mesh_when_gmsh_is_available(tmp_path) -> None:
    gmsh = pytest.importorskip("gmsh")
    bearing = BearingGeometry(
        "SYNTHETIC-MESH-TEST",
        "deep_groove_ball",
        0.020,
        0.050,
        0.014,
        0.035,
        0.006,
        3,
    )
    output = tmp_path / "bearing-oil.msh"

    result = generate_bearing_cfd_mesh(
        build_bearing_cfd_layout(bearing),
        output,
        global_mesh_size_m=0.004,
        rolling_element_refinement_factor=0.8,
    )

    assert result.generated
    assert result.output_path == output
    assert result.cell_count > 0
    assert output.is_file()
    gmsh.initialize()
    try:
        gmsh.open(str(output))
        physical_names = {
            gmsh.model.getPhysicalName(dimension, tag)
            for dimension, tag in gmsh.model.getPhysicalGroups()
        }
    finally:
        gmsh.finalize()
    assert physical_names == {
        "oil-domain",
        "inner-ring-wall",
        "outer-ring-wall",
        "rolling-element-walls",
    }
