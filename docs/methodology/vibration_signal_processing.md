# Vibration Signal Processing: Single-Sided FFT

The initial signal-analysis module accepts acceleration samples and their time coordinates. It validates the input and computes a single-sided amplitude spectrum using the real FFT.

## Sampling requirements

For \(N\) uniformly spaced samples with sample interval \(\Delta t\):

\[
f_s=\frac{1}{\Delta t},\qquad
\Delta f=\frac{f_s}{N},\qquad
f_{Nyquist}=\frac{f_s}{2}
\]

The sampling frequency must be high enough to capture the frequency range of interest. The frequency resolution depends on the record duration and sample count.

## Processing steps

1. Validate equal-length, finite, one-dimensional time and acceleration arrays.
2. Check strictly increasing and approximately uniform time steps.
3. Optionally remove the mean value (DC component).
4. Apply a Hann or rectangular window.
5. Compute the real FFT and correct amplitude for window coherent gain.
6. Return frequency bins, amplitude values, and the dominant non-DC frequency.

## Limitations

This is a basic spectrum estimator. It does not implement resampling, order tracking, envelope demodulation, spectral averaging, kurtosis, or automatic fault classification. For non-stationary speed or impulsive bearing faults, additional signal-processing methods are required.
