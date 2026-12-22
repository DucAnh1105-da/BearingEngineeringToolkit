# Reading a Fluent-Native Mesh with PyFluent

## Scope

The PyFluent adapter reads either a Fluent-native Common Fluids Format (CFF) mesh (.msh.h5) or a GAMBIT Neutral volume mesh (.neu) into a running solver session. Gmsh .msh files are not accepted directly.

## API

The implementation calls the PyFluent settings command:

    solver_session.settings.file.read_mesh(file_name=mesh_path)

The mesh file must already exist. Fluent's mesh-reading command supports GAMBIT meshes as well as its native mesh formats. This operation imports a mesh only; it does not define materials, boundary conditions, physical models, or solution controls.

## Gmsh interoperability

The toolkit can export its named physical groups directly as GAMBIT Neutral .neu. Gmsh's neutral writer writes the fluid volume as an element group and named boundary surfaces as GAMBIT boundary-condition sets. Fluent imports GAMBIT volume meshes through its mesh-reading/import path. The Gmsh .msh file itself is still a different format and must not be renamed to .msh.h5.

## Verification

Unit tests use a fake PyFluent client to verify path validation, method forwarding for both supported formats, missing-file handling, and closed-session behavior. They do not launch Fluent or verify a real mesh import. A live import test still requires an installed and licensed Fluent environment and a valid GAMBIT Neutral or Fluent CFF mesh.
