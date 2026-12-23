# Fluent environment preflight

Run an Ansys-independent prerequisite inspection:

```python
from bearing_toolkit.cfd import diagnose_fluent_environment

report = diagnose_fluent_environment()
print(report.to_dict())
```

The report checks the Python runtime, installed `ansys-fluent-core` package and
version, a Fluent executable configured by `ANSYS_FLUENT_EXECUTABLE` or found
on `PATH`, and the presence of common license environment-variable names.
License values are never copied into the report.

This is a non-invasive preflight. It does not launch Fluent, connect to a remote
Fluent server, acquire a license, validate license-server reachability, or prove
that a solver can initialize. A positive `ready_for_live_fluent` result means
only that the basic local prerequisites appear configured. A real session and
smoke test are still required for M7.3 and M7.4.
