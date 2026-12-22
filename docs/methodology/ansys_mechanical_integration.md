# Ansys Mechanical Integration

## Architecture

The toolkit uses PyMechanical remote-session mode. Mechanical runs as a separate process and Python communicates with it through the PyMechanical client. This keeps solver memory and GUI execution separate from the main toolkit process.

## Installation

Install the optional dependency in the toolkit environment:

```powershell
python -m pip install -e ".[ansys]"
```

Ansys Mechanical must also be installed and licensed separately. The adapter does not install or provide an Ansys license.

## Example

```python
from bearing_toolkit.simulation.ansys_mechanical import (
    MechanicalSession,
    MechanicalSessionConfig,
)

session = MechanicalSession.launch(
    MechanicalSessionConfig(
        executable_path=r"C:\Program Files\ANSYS Inc\v261\aisol\bin\winx64\AnsysWBU.exe",
        batch=True,
    )
)
print(session.product_information)
session.add_static_structural_analysis()
```

Omit executable_path when PyMechanical can locate the installed Mechanical version automatically. The executable path above is an example only; confirm the actual installation directory on the target computer.

## Current boundary

V0.6 provides session launch and script-execution plumbing plus a helper that creates an empty Static Structural analysis object. It does **not** yet build a bearing model, assign contacts/materials, generate a solver mesh, apply loads/supports, solve, or extract result fields.

The integration must be tested on the target Ansys installation because the open-source CI environment does not contain Mechanical or its license.


## Session lifecycle

Use the adapter as a context manager so the remote Mechanical process is closed when the workflow exits. The adapter exposes the documented PyMechanical `launch_mechanical`, `run_python_script`, `run_python_script_from_file`, and `exit` operations. The CI tests use a fake client; they do not launch Ansys.
