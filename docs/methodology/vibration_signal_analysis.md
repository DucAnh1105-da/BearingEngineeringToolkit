# Vibration signal analysis

The web API exposes a bounded, Ansys-independent vibration screening calculation at
`POST /api/v1/vibration/analyze`. The web workspace accepts a CSV file with either
one signal column or two columns containing time and signal. A header row is optional.

## Input contract

- `sampling_rate_hz`: positive sampling rate in Hz, limited to 2 MHz.
- `samples`: 16 to 65,536 finite, uniformly sampled values.
- Two-column CSV input uses the first column as time in seconds and infers the sampling
  rate from the median time interval. The browser rejects non-monotonic time and
  interval variation greater than 1%.
- The signal's physical unit is not inferred. Acceleration data should be labelled and
  interpreted in the unit used by the source file.

## Time-domain indicators

The API removes the arithmetic mean before calculating AC indicators:

```text
x_ac[n] = x[n] - mean(x)
RMS = sqrt(mean(x_ac^2))
Peak = max(abs(x_ac))
Peak-to-peak = max(x) - min(x)
Crest factor = Peak / RMS
Pearson kurtosis = mean(x_ac^4) / mean(x_ac^2)^2
```

Pearson kurtosis uses 3 as the Gaussian reference. It is not excess kurtosis.

## Frequency-domain method

The API applies a Hann window to the mean-removed signal, computes a real FFT, and
forms a single-sided amplitude spectrum. Amplitudes are corrected for the Hann window's
coherent gain; interior positive-frequency bins are doubled, while DC and (for even
record lengths) Nyquist are not. The reported frequency resolution is
`sampling_rate_hz / sample_count`.

The workspace can overlay FTF, BPFO, BPFI and BSF reference frequencies from the
bearing-kinematics calculator. These are theoretical kinematic reference lines, not
automatic fault labels. The overlay is only meaningful when the analysed signal and
bearing calculation refer to the same operating condition and sensor location.

## Limitations

- Assumes uniform sampling; no resampling or anti-alias filtering is performed.
- No band-pass filtering, envelope demodulation, order tracking, cepstrum, or automated
  fault classifier is included.
- FFT amplitudes are affected by record duration, leakage, windowing, sensor mounting,
  and operating conditions.
- RMS, crest factor, kurtosis and spectral peaks are screening indicators only. They
  must not be treated as a standalone bearing-health verdict.
- The API does not store uploaded data or run Ansys/Fluent solvers.

## Example request

```json
{
  "sampling_rate_hz": 25600.0,
  "samples": [0.01, -0.02, 0.015, 0.006, 0.0, -0.01, 0.02, -0.005,
              0.009, -0.014, 0.018, -0.003, 0.004, -0.011, 0.016, -0.008]
}
```

Use at least 16 samples; the example values are illustrative, not measured bearing data.


## Advanced vibration analyses

The API also calculates:

- **Envelope spectrum:** an ideal frequency-domain band-pass over the user-selected carrier band, followed by an FFT-based analytic signal (Hilbert transform), envelope magnitude, mean removal and Hann-windowed spectrum. The carrier band must lie below Nyquist. Select it based on the machine, sensor, resonance and sampling setup; the default is only a starting point.
- **Welch PSD:** 50%-overlapped Hann-windowed segments (up to 2,048 samples) averaged into a single-sided power spectral density. Segment count and frequency resolution depend on record length.
- **Spectral features:** amplitude-weighted spectral centroid, power-weighted RMS frequency and spectral flatness.
- **Frequency-band RMS:** approximate RMS contributions from fixed frequency bands, truncated at Nyquist. The finite record's FFT-bin resolution limits narrow-band accuracy.
- **Constant-speed order spectrum:** frequency bins divided by shaft frequency when shaft speed is supplied. This is a fixed-speed order axis, not computed order tracking for a changing RPM signal.

Envelope demodulation is sensitive to carrier-band selection and edge effects from finite records. The ideal FFT band-pass is not a substitute for a designed analog anti-alias filter or a validated bearing-specific demodulation procedure. Welch PSD values are density estimates and should not be confused with FFT amplitude. Spectral features are descriptors, not condition thresholds. Frequency-band RMS is approximate.

Variable-speed order tracking, tachometer pulse resampling, synchronous averaging, cepstrum, automated fault classification and trend alarms are not implemented.
