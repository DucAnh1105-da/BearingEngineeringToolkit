# Rotating-Wall Torque Monitor CSV Import

## CSV format

The importer reads a header-based CSV file with two explicitly selected columns:

```csv
iteration,torque_nm
100,-0.121
200,-0.122
300,-0.1215
```

The torque column must contain signed torque values in N m. The iteration column must contain integer solver iteration identifiers in strictly increasing order. UTF-8 and UTF-8-with-BOM files are supported.

No automatic unit conversion or column-name guessing is performed. If Fluent exports a different header, pass its exact name through `iteration_column` and `torque_column`.

## Python API

```python
from bearing_toolkit.cfd import load_rotating_wall_torque_csv

history = load_rotating_wall_torque_csv(
    "reports/rotor_torque.csv",
    iteration_column="iteration",
    torque_column="torque_nm",
)
assessment = history.assess(window_size=10, max_relative_range_percent=2.0)
print(assessment.to_dict())
```

If `window_size` is omitted, the assessment uses the last 10 samples or all samples when fewer than 10 are available.

## Validation

The importer rejects missing columns, fewer than two samples, non-numeric values, non-integer iterations, non-finite torque values, and non-increasing iteration sequences. Empty rows are ignored.

## Limitations

This utility only imports and assesses a CSV file. It does not connect to Fluent, create report definitions, or export monitor histories from a solver. Confirm the selected monitor is the rotor wall and that the exported torque axis/origin and units are consistent before interpreting the result.
