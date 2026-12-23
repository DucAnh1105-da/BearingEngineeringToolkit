# Portions of the generated Mechanical script adapt the body-selection,
# material-assignment, meshing, and static-analysis sequence in the official
# PyMechanical valve example at the immutable upstream revision below.
# Source: https://github.com/ansys/pymechanical/blob/6df1ccb091e1b41b717f1a3e12527e72d7a92fc3/examples/01_basic/valve.py
# Upstream commit: 6df1ccb091e1b41b717f1a3e12527e72d7a92fc3
# Copyright (C) 2022 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# MIT license notice: see THIRD_PARTY_NOTICES.md.
"""Reusable Mechanical preprocessing workflow for a STEP bearing model."""

import json
from math import isfinite
from pathlib import Path

from bearing_toolkit.simulation.ansys_mechanical import MechanicalSession


def prepare_static_structural_model(
    session: MechanicalSession,
    geometry_file: str | Path,
    mesh_size_m: float,
    material_name: str = "Structural Steel",
):
    """Import STEP geometry, assign a material, generate a mesh, and add analysis.

    This function intentionally stops before boundary conditions and solving.
    Named selections and physically meaningful supports/loads must be defined
    for the actual bearing-system model before solving.
    """
    if not isinstance(session, MechanicalSession):
        raise TypeError("session must be a MechanicalSession instance")
    path = Path(geometry_file).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Geometry file does not exist: {path}")
    if path.suffix.lower() not in {".step", ".stp"}:
        raise ValueError("geometry_file must be a STEP file (.step or .stp)")
    if (
        isinstance(mesh_size_m, bool)
        or not isinstance(mesh_size_m, (int, float))
        or not isfinite(mesh_size_m)
        or mesh_size_m <= 0.0
    ):
        raise ValueError("mesh_size_m must be a finite positive value")
    if not isinstance(material_name, str) or not material_name.strip():
        raise ValueError("material_name must not be empty")

    geometry_literal = json.dumps(str(path))
    material_literal = json.dumps(material_name)
    mesh_size_literal = json.dumps(f"{mesh_size_m:.12g} [m]")

    script = f"""
geometry_file = {geometry_literal}
material_name = {material_literal}
mesh_size = {mesh_size_literal}

geometry_import = Model.GeometryImportGroup.AddGeometryImport()
geometry_format = Ansys.Mechanical.DataModel.Enums.GeometryImportPreference.Format.Automatic
geometry_preferences = Ansys.ACT.Mechanical.Utilities.GeometryImportPreferences()
geometry_preferences.ProcessNamedSelections = True
geometry_preferences.ProcessCoordinateSystems = True
geometry_import.Import(geometry_file, geometry_format, geometry_preferences)

material_assignment = Model.Materials.AddMaterialAssignment()
material_assignment.Material = material_name
selection_info = ExtAPI.SelectionManager.CreateSelectionInfo(
    Ansys.ACT.Interfaces.Common.SelectionTypeEnum.GeometryEntities
)
selection_info.Ids = [
    body.GetGeoBody().Id
    for body in Model.Geometry.GetChildren(
        Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory.Body, True
    )
]
material_assignment.Location = selection_info

Model.Mesh.ElementSize = Quantity(mesh_size)
Model.Mesh.GenerateMesh()
Model.AddStaticStructuralAnalysis()
len(Model.Geometry.GetChildren(
    Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory.Body, True
))
"""
    return session.run_python_script(script)
