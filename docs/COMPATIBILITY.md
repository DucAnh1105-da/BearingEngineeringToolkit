# Compatibility Matrix

| Component | Declared target | Evidence in this repository |
|---|---|---|
| Python | 3.14 or newer | GitHub Actions is configured for Python 3.14. Windows local suite was run with Python 3.14.10; one Gmsh integration test was skipped because the runtime was unavailable. |
| Operating system | Windows 11 and Ubuntu CI | Local Python/unit checks ran on Windows 11. GitHub Actions runs on `ubuntu-latest`. Other operating systems are not currently claimed. |
| Core calculations and CLI | No required runtime dependencies | Core package, CLI, configuration workflow, JSON/CSV exports, and tests use the standard library. |
| Gmsh | Optional, `gmsh>=4.13` | Mesh generation tests require the Gmsh Python module and native runtime. They are skipped when the runtime is unavailable. |
| PyMechanical | Optional, `ansys-mechanical-core>=0.13.5` | Adapter calls are mocked in automated tests. No live Mechanical solve is claimed. |
| PyFluent | Optional, `ansys-fluent-core>=0.45.1` | Adapter and workflow calls are mocked in automated tests. No live Fluent solve is claimed. |

Package installation does not install or license Ansys products. Compatibility with a
particular solver release must be checked on a machine with that release installed.
