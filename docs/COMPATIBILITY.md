# Compatibility Matrix

| Component | Declared target | Evidence in this repository |
|---|---|---|
| Python | 3.14 or newer (declared minimum) | Verified evidence is Python 3.14.10 on Windows 11 and Python 3.14 on Ubuntu GitHub Actions; later Python versions are permitted by metadata but have not been tested here. |
| Operating system | Windows 11 and Ubuntu CI | Local Python and native-Gmsh tests ran on Windows 11. GitHub Actions is configured for `ubuntu-latest`. Other operating systems are not currently claimed. |
| Core calculations and CLI | No required runtime dependencies | Core package, CLI, configuration workflow, JSON/CSV exports, and tests use the standard library. |
| Gmsh | Optional, `gmsh>=4.13` | The bearing-mesh integration suite passed locally against official native Gmsh 4.13.0, 4.13.1 and 5.0.0 SDKs on Python 3.14.10. Published GitHub Actions run [51315509512](https://github.com/DucAnh1105-da/BearingEngineeringToolkit/actions/runs/51315509512) passed the full suite with 4.13.0 and 5.0.0 (484 passed, 0 failed, 0 skipped in each job). Tests using Gmsh skip when its Python module/native runtime is absent, so a skipped test is not compatibility evidence. |
| PyMechanical | Optional, `ansys-mechanical-core>=0.13.5` | Adapter calls are mocked in automated tests. No live Mechanical solve is claimed. |
| PyFluent | Optional, `ansys-fluent-core>=0.45.1` | Adapter and workflow calls are mocked in automated tests. No live Fluent solve is claimed. |

Package installation does not install or license Ansys products. Compatibility with a
particular solver release must be checked on a machine with that release installed.

## N0 mesh evidence boundary

The local Gmsh-enabled tests generate `.msh` files, reopen them, and inspect volume
elements, named physical groups, boundary topology and positive finite `minSICN`
quality values. These are local mesh-generation checks, not Fluent-import checks.
No Fluent import or solver run has been executed. N0's published GitHub Actions run
[51315509512](https://github.com/DucAnh1105-da/BearingEngineeringToolkit/actions/runs/51315509512)
verified the Gmsh 4.13.0 and 5.0.0 matrix, including actual integration tests with
zero skips. This CI evidence does not establish Fluent import compatibility or
solver validity.
