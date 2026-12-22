# Ansys Fluent Integration

The toolkit provides an optional PyFluent wrapper for launching a local Fluent solver process, checking server health, issuing TUI commands, and closing the session.

## Installation

```powershell
python -m pip install -e ".[cfd]"
```

PyFluent requires a separately installed and licensed Ansys Fluent application. The current PyFluent documentation supports Python 3.12–3.14 and Fluent 2024 R2 SP05 and later releases.

## Example

```python
from bearing_toolkit.simulation.ansys_fluent import FluentSession

with FluentSession.launch() as fluent:
    print(fluent.product_version)
    if fluent.is_server_healthy():
        fluent.execute_tui("/report/system/proc-stats")
```

The default launch uses two solver processes to avoid oversubscribing a typical student laptop. Adjust the processor count explicitly when appropriate.

## Current boundary

This adapter is session plumbing only. It does not create a fluid domain, generate boundary layers, assign turbulence or multiphase models, set boundary conditions, initialize, iterate, or validate a CFD solution. Those steps require a well-defined lubrication-flow geometry and a validated physical model.
