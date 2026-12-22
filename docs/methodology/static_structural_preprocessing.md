# Static Structural Preprocessing Workflow

The first reusable Mechanical workflow accepts a STEP geometry file, imports it, assigns an existing Engineering Data material to all imported bodies, generates a global mesh, and inserts a Static Structural analysis.

## Example

```python
from bearing_toolkit.simulation import MechanicalSession
from bearing_toolkit.simulation.ansys_workflows import prepare_static_structural_model

with MechanicalSession.launch() as session:
    prepare_static_structural_model(
        session,
        geometry_file="models/bearing_assembly.step",
        mesh_size_m=0.0015,
        material_name="Structural Steel",
    )
```

The material name must already exist in the Mechanical project material library. The mesh size is expressed in metres.

## Deliberate stopping point

This workflow does not apply supports or loads and does not solve the model. A real bearing assembly requires physically justified support conditions, load paths, contact definitions, and mesh-convergence studies. These cannot be inferred safely from a generic STEP file. Define and review them for the actual system before solving.

The script is based on the official PyMechanical static structural workflow pattern. It must still be exercised on the target Ansys installation and geometry file.
