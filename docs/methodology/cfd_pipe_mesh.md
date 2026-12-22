# Gmsh Mesh for a Circular Oil-Feed Passage

## Purpose

This module creates a simple 3D cylindrical fluid volume and labels its boundary surfaces for a later CFD setup.

## Physical groups

| Physical name | Dimension | Meaning |
|---|---:|---|
| inlet | 2 | Circular inlet face at z = 0 |
| outlet | 2 | Circular outlet face at z = L |
| wall | 2 | Cylindrical wetted wall |
| fluid | 3 | Enclosed fluid volume |

The mesh is generated with first-order tetrahedral elements using the requested target size.

## Important file-format limitation

The generated .msh file uses the Gmsh mesh format (version 2.2). It is not a Fluent-native mesh file. Do not assume that renaming the extension makes it compatible with Fluent. A conversion/import path must be selected and verified separately before using this mesh in Fluent.

## Modeling assumptions

- Straight, constant-diameter circular passage.
- Single connected fluid volume.
- No solid bearing or housing domain.
- No rotating surfaces, oil-air interface, cavitation, or thermal coupling.
- Mesh size is a global target, not a boundary-layer or y-plus-controlled mesh strategy.

## Fluent interoperability

Use `generate_circular_pipe_neutral_mesh(config, "pipe.neu")` to create the Fluent-compatible GAMBIT Neutral export. The file includes named fluid, inlet, outlet, and wall groups. `FluentSession.read_fluent_mesh` reads either this .neu file or a Fluent-native .msh.h5 file. A Gmsh .msh file remains deliberately unsupported by the Fluent reader.

## Verification status

Unit tests mock the Gmsh API for geometry creation and output routing. An optional integration test runs Gmsh and inspects the generated .neu file when the Gmsh dependency is installed. A live Fluent import still requires an installed and licensed Fluent environment.
