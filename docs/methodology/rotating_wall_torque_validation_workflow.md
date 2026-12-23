# Integrated Rotating-Wall Torque Validation

## Purpose

This workflow combines two independent checks on a Fluent rotor-wall torque monitor CSV:

1. Final-window monitor stability, based on peak-to-peak variation and sign consistency.
2. Comparison of the final-window mean absolute torque against an analytical narrow-gap Couette estimate.

Overall acceptance requires both checks to pass.

## Command-line example

```powershell
python examples/cfd/validate_rotating_wall_torque_csv.py reports/rotor_torque.csv --analytical-torque-nm 0.121
```

Optional settings include `--window-size`, `--max-range-percent`, `--relative-error-limit-percent`, and `--absolute-error-limit-nm`. Column names can be changed with `--iteration-column` and `--torque-column`.

## Python API

```python
from bearing_toolkit.cfd import (
    load_rotating_wall_torque_csv,
    validate_rotating_wall_torque_csv,
)

history = load_rotating_wall_torque_csv("reports/rotor_torque.csv")
report = validate_rotating_wall_torque_csv(
    history,
    analytical_torque_nm=0.121,
    window_size=10,
    max_relative_range_percent=2.0,
    relative_error_limit_percent=5.0,
)
print(report.to_dict())
```

## JSON and CSV report export

The command-line example can persist the combined report atomically:

```powershell
python examples/cfd/validate_rotating_wall_torque_csv.py reports/rotor_torque.csv --analytical-torque-nm 0.121 --output reports/torque-validation.json
```

Use a `.csv` extension for a flattened one-row CSV report. Both formats include a schema version and report type.

## Interpretation and limitations

The comparison uses the mean magnitude from the selected final monitor window. The analytical reference is the simplified concentric-cylinder, narrow-gap, Newtonian Couette estimate documented in the rotating-wall methodology. The tolerance values are user-configurable screening criteria, not universal acceptance standards.

A passing report does not prove mesh independence, correct wall torque axis/origin, correct boundary conditions, or validity of the simplified Couette assumptions. Confirm the Fluent report is for the rotor wall and uses N m before comparison. This workflow does not start Fluent or claim live solver validation.
