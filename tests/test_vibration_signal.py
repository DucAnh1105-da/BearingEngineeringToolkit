import numpy as np
import pytest

from bearing_toolkit.dynamics.vibration import analyze_acceleration_signal


def make_signal(
    frequency_hz: float = 50.0,
    amplitude_m_s2: float = 2.5,
    sample_rate_hz: float = 2048.0,
    sample_count: int = 4096,
) -> tuple[np.ndarray, np.ndarray]:
    time_s = np.arange(sample_count) / sample_rate_hz
    acceleration = amplitude_m_s2 * np.sin(2.0 * np.pi * frequency_hz * time_s)
    return time_s, acceleration


def test_hann_spectrum_recovers_sinusoid_frequency_and_amplitude() -> None:
    time_s, acceleration = make_signal()
    result = analyze_acceleration_signal(time_s, acceleration)
    assert result.dominant_frequency_hz == pytest.approx(50.0)
    assert result.dominant_amplitude_m_s2 == pytest.approx(2.5, rel=1e-3)
    assert result.sample_rate_hz == pytest.approx(2048.0)
    assert result.frequency_resolution_hz == pytest.approx(0.5)


def test_rectangular_window_recovers_bin_centered_tone() -> None:
    time_s, acceleration = make_signal()
    result = analyze_acceleration_signal(time_s, acceleration, window="rectangular")
    assert result.dominant_frequency_hz == pytest.approx(50.0)
    assert result.dominant_amplitude_m_s2 == pytest.approx(2.5, rel=1e-10)


def test_constant_offset_is_removed_when_detrending() -> None:
    time_s, acceleration = make_signal()
    result = analyze_acceleration_signal(time_s, acceleration + 12.0, detrend=True)
    assert result.dominant_amplitude_m_s2 == pytest.approx(2.5, rel=1e-3)


def test_mismatched_lengths_are_rejected() -> None:
    with pytest.raises(ValueError, match="equal lengths"):
        analyze_acceleration_signal([0.0, 0.1, 0.2, 0.3], [1.0, 2.0, 3.0])


def test_non_uniform_sampling_is_rejected() -> None:
    with pytest.raises(ValueError, match="uniformly sampled"):
        analyze_acceleration_signal(
            [0.0, 0.1, 0.2, 0.31],
            [0.0, 1.0, 0.0, -1.0],
        )


def test_non_finite_signal_is_rejected() -> None:
    with pytest.raises(ValueError, match="finite"):
        analyze_acceleration_signal([0.0, 0.1, 0.2, 0.3], [0.0, 1.0, float("nan"), -1.0])


def test_unsupported_window_is_rejected() -> None:
    time_s, acceleration = make_signal()
    with pytest.raises(ValueError, match="window"):
        analyze_acceleration_signal(time_s, acceleration, window="blackman")


def test_non_monotonic_time_is_rejected() -> None:
    with pytest.raises(ValueError, match="strictly increasing"):
        analyze_acceleration_signal([0.0, 0.1, 0.1, 0.3], [0.0, 1.0, 0.0, -1.0])

def test_non_string_window_is_rejected() -> None:
    time_s, acceleration = make_signal()
    with pytest.raises(ValueError, match="window"):
        analyze_acceleration_signal(time_s, acceleration, window=[])
