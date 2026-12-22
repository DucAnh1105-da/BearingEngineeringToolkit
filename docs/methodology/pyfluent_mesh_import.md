# Reading a Fluent-Native Mesh with PyFluent

## Scope

The PyFluent adapter can read an existing Fluent-native Common Fluids Format (CFF) mesh file into a running solver session. The current wrapper accepts only the unambiguous .msh.h5 extension.

## API

The implementation calls the PyFluent settings command:

    solver_session.settings.file.read_mesh(file_name=mesh_path)

The mesh file must already exist and must be a Fluent-native mesh. This operation imports a mesh only; it does not define materials, boundary conditions, physical models, or solution controls.

## Gmsh interoperability

The toolkit's circular-pipe mesher currently exports a Gmsh-format .msh file. That file must not be passed to the Fluent CFF reader or merely renamed to .msh.h5. A separately validated conversion or Fluent Meshing workflow is required.

## Verification

Unit tests use a fake PyFluent client to verify path validation, method forwarding, missing-file handling, and closed-session behavior. They do not launch Fluent or verify a real mesh import. A live import test still requires an installed and licensed Fluent environment and a valid Fluent-native mesh file.
