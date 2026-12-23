# V0.42 — Rotating-Wall Torque Monitor Stability

## Purpose

This utility evaluates the final window of a signed Fluent rotor-wall torque monitor history. It is Ansys-independent and does not connect to Fluent or extract monitor files itself.

## Method

For the final (N) samples, the utility converts torque to magnitude, then calculates:

[
T_{mean}=\frac{1}{N}\sum_{i=1}^{N}|T_i|
]

[
R_{pp}=\max(|T_i|)-\min(|T_i|),\qquad
R_{rel}=100\frac{R_{pp}}{T_{mean}}
]

The history is considered stable when the relative peak-to-peak range is at or below the user-supplied limit and the signed values do not reverse sign within the final window. The default window uses the last 10 samples, or all available samples when fewer than 10 are supplied. The default range limit is 2%; it is a software default, not a universal CFD convergence criterion.

If the mean magnitude is zero, relative range is undefined. A constant zero-torque window passes; any non-zero spread does not.

## Example

```python
from bearing_toolkit.cfd import assess_rotating_wall_torque_history

assessment = assess_rotating_wall_torque_history(
    iterations=(100, 200, 300, 400, 500),
    torque_values_nm=(-0.121, -0.122, -0.1215, -0.122, -0.1218),
    window_size=5,
    max_relative_range_percent=2.0,
)
print(assessment.to_dict())
print("STABLE" if assessment.stable else "UNSTABLE")
```

Use torque samples from the rotor wall only, with one consistent Fluent torque axis and origin. Do not combine rotor and housing reports.

## Limitations

A stable monitor window does not prove mesh independence, physical correctness, correct boundary conditions, or a valid turbulence/laminar model. It only screens the variation in the selected final torque history window. Choose the window length and tolerance based on solver behavior and the intended engineering decision.
