# SPDX-License-Identifier: Apache-2.0
"""Time-domain validation and single-sided FFT spectrum for vibration signals."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VibrationSpectrum:
    """Single-sided acceleration amplitude spectrum."""

    frequency_hz: tuple[float, ...]
    amplitude_m_s2: tuple[float, ...]
    sample_rate_hz: float
    frequency_resolution_hz: float
    sample_count: int
    dominant_frequency_hz: float
    dominant_amplitude_m_s2: float


def analyze_acceleration_signal(
    time_s: Sequence[float],
    acceleration_m_s2: Sequence[float],
    window: str = "hann",
    detrend: bool = True,
) -> VibrationSpectrum:
    """Compute a single-sided FFT amplitude spectrum from uniformly sampled data.

    The amplitude is corrected for window coherent gain. This function does not
    perform order tracking, envelope analysis, or bearing-fault classification.
    """
    try:
        import numpy as np
    except ImportError as exc:
        raise ImportError(
            "NumPy is required for vibration spectrum analysis. "
            "Install the optional 'numerical' dependencies."
        ) from exc

    if not isinstance(detrend, bool):
        raise TypeError("detrend must be a boolean")
    if not isinstance(window, str) or window not in {"hann", "rectangular"}:
        raise ValueError("window must be 'hann' or 'rectangular'")

    try:
        time_values = np.asarray(time_s, dtype=float)
        signal_values = np.asarray(acceleration_m_s2, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("time and acceleration inputs must be numeric sequences") from exc

    if time_values.ndim != 1 or signal_values.ndim != 1:
        raise ValueError("time and acceleration inputs must be one-dimensional")
    if time_values.size != signal_values.size:
        raise ValueError("time and acceleration inputs must have equal lengths")
    if time_values.size < 4:
        raise ValueError("at least four samples are required")
    if not np.all(np.isfinite(time_values)):
        raise ValueError("time values must be finite")
    if not np.all(np.isfinite(signal_values)):
        raise ValueError("acceleration values must be finite")

    time_steps = np.diff(time_values)
    if np.any(time_steps <= 0.0):
        raise ValueError("time values must be strictly increasing")

    sample_interval = float(np.mean(time_steps))
    uniformity_error = float(np.max(np.abs(time_steps - sample_interval)))
    if uniformity_error > max(1e-12, sample_interval * 1e-3):
        raise ValueError("time values must be uniformly sampled within 0.1%")

    sample_count = int(signal_values.size)
    sample_rate = 1.0 / sample_interval
    processed_signal = signal_values.copy()
    if detrend:
        processed_signal -= np.mean(processed_signal)

    if window == "hann":
        window_values = np.hanning(sample_count)
    else:
        window_values = np.ones(sample_count, dtype=float)

    coherent_gain_sum = float(np.sum(window_values))
    if coherent_gain_sum <= 0.0:
        raise ValueError("window has zero coherent gain")

    transformed = np.fft.rfft(processed_signal * window_values)
    amplitude = np.abs(transformed) * (2.0 / coherent_gain_sum)
    amplitude[0] *= 0.5
    if sample_count % 2 == 0:
        amplitude[-1] *= 0.5

    frequency = np.fft.rfftfreq(sample_count, d=sample_interval)
    peak_index = int(np.argmax(amplitude[1:]) + 1)

    return VibrationSpectrum(
        frequency_hz=tuple(float(value) for value in frequency),
        amplitude_m_s2=tuple(float(value) for value in amplitude),
        sample_rate_hz=sample_rate,
        frequency_resolution_hz=sample_rate / sample_count,
        sample_count=sample_count,
        dominant_frequency_hz=float(frequency[peak_index]),
        dominant_amplitude_m_s2=float(amplitude[peak_index]),
    )
