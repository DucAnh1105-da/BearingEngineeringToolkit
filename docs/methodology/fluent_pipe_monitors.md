# Automated Fluent pipe report monitors

## Purpose

The laminar pipe workflow creates four surface report definitions before solution initialization:

| Definition | Report operation | Surface |
|---|---|---|
| `pressure-inlet` | Area-weighted average of static pressure | Configured inlet |
| `pressure-outlet` | Area-weighted average of static pressure | Configured outlet |
| `mass-flow-inlet` | Surface mass-flow-rate integral | Configured inlet |
| `mass-flow-outlet` | Surface mass-flow-rate integral | Configured outlet |

Each definition requests a report file and report plot. Fluent names the generated plot and file objects by appending `-rplot` and `-rfile` to the report-definition name.

## Use

The default `LaminarPipeCaseConfig` enables monitor creation:

```python
result = run_laminar_pipe_case(session, "pipe.neu", config)
```

To use a preconfigured Fluent case without creating or replacing these report definitions, set:

```python
config = LaminarPipeCaseConfig(
    ...,
    create_report_monitors=False,
)
```

The helper can also be called directly:

```python
from bearing_toolkit.simulation import configure_laminar_pipe_monitors

setup = configure_laminar_pipe_monitors(
    session.client.settings,
    inlet_zone_name="inlet",
    outlet_zone_name="outlet",
)
print(setup.mass_flow_inlet_monitor)
```

## Important limitations

- Definitions use fixed names. Calling the setup repeatedly replaces those named definitions.
- The workflow creates separate inlet and outlet pressure histories, not an algebraic pressure-drop history.
- `assess_fluent_solver_convergence` currently requires one pressure-drop monitor set. Create that expression report separately in Fluent before using the pressure-stability criterion.
- CI uses fake settings objects. It verifies the PyFluent settings-tree configuration, not successful creation in a live Fluent process.
- Confirm generated report plot names and monitor history availability in the installed Fluent/PyFluent version before interpreting results.
