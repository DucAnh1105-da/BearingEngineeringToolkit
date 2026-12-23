# SPDX-License-Identifier: Apache-2.0
"""CSV import utilities for rotating-wall torque monitor histories."""

import csv
from dataclasses import dataclass
from pathlib import Path

from bearing_toolkit.cfd.torque_history import (
    RotatingWallTorqueHistoryAssessment,
    assess_rotating_wall_torque_history,
)


@dataclass(frozen=True, slots=True)
class RotatingWallTorqueCsvData:
    """Validated iteration and signed torque samples imported from a CSV file."""

    source_path: str
    iteration_column: str
    torque_column: str
    iterations: tuple[int, ...]
    torque_values_nm: tuple[float, ...]

    def assess(
        self,
        *,
        window_size: int | None = None,
        max_relative_range_percent: float = 2.0,
    ) -> RotatingWallTorqueHistoryAssessment:
        """Assess the imported history using the shared stability evaluator."""
        return assess_rotating_wall_torque_history(
            self.iterations,
            self.torque_values_nm,
            window_size=window_size,
            max_relative_range_percent=max_relative_range_percent,
        )


def load_rotating_wall_torque_csv(
    path: str | Path,
    *,
    iteration_column: str = "iteration",
    torque_column: str = "torque_nm",
) -> RotatingWallTorqueCsvData:
    """Load a CSV torque monitor with explicitly named iteration and torque columns.

    The file must have a header row and contain finite numeric values. Iterations
    are parsed as integers and must be strictly increasing. Torque is signed and
    expressed in N m; no unit conversion or automatic column guessing is done.
    """
    if not isinstance(iteration_column, str) or not iteration_column.strip():
        raise ValueError("iteration_column must be a non-empty string")
    if not isinstance(torque_column, str) or not torque_column.strip():
        raise ValueError("torque_column must be a non-empty string")
    if iteration_column == torque_column:
        raise ValueError("iteration_column and torque_column must be different")

    source = Path(path)
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            headers = reader.fieldnames
            if not headers:
                raise ValueError("CSV file must contain a header row")
            if len(headers) != len(set(headers)):
                raise ValueError("CSV header names must be unique")
            if iteration_column not in headers or torque_column not in headers:
                raise ValueError(
                    f"CSV must contain columns {iteration_column!r} and {torque_column!r}"
                )

            iterations: list[int] = []
            torques: list[float] = []
            for row_number, row in enumerate(reader, start=2):
                if row is None or all(
                    value is None or (isinstance(value, str) and not value.strip())
                    for value in row.values()
                ):
                    continue
                if None in row:
                    raise ValueError(f"unexpected extra fields on CSV row {row_number}")
                iteration_text = row.get(iteration_column)
                torque_text = row.get(torque_column)
                if iteration_text is None or torque_text is None:
                    raise ValueError(f"missing required value on CSV row {row_number}")
                try:
                    iteration_float = float(iteration_text.strip())
                    torque = float(torque_text.strip())
                except (AttributeError, ValueError) as exc:
                    raise ValueError(f"non-numeric value on CSV row {row_number}") from exc
                if not iteration_float.is_integer():
                    raise ValueError(f"iteration must be an integer on CSV row {row_number}")
                iterations.append(int(iteration_float))
                torques.append(torque)
    except OSError as exc:
        raise OSError(f"could not read torque monitor CSV: {source}") from exc

    if len(iterations) < 2:
        raise ValueError("CSV must contain at least two torque monitor samples")

    # Reuse the core evaluator's strict iteration and finite-number validation.
    assess_rotating_wall_torque_history(tuple(iterations), tuple(torques))
    return RotatingWallTorqueCsvData(
        source_path=str(source),
        iteration_column=iteration_column,
        torque_column=torque_column,
        iterations=tuple(iterations),
        torque_values_nm=tuple(torques),
    )
