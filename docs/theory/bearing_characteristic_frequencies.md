# Ball-Bearing Characteristic Frequencies

For an inner ring rotating at shaft frequency \(f_r=n/60\), a stationary outer ring, rolling-element count \(Z\), ball diameter \(d\), pitch diameter \(D\), and contact angle \(\alpha\), define:

\[
\gamma=\frac{d}{D}\cos\alpha
\]

The ideal kinematic frequencies are:

\[
FTF=\frac{f_r}{2}(1-\gamma)
\]

\[
BPFO=\frac{Zf_r}{2}(1-\gamma),\qquad
BPFI=\frac{Zf_r}{2}(1+\gamma)
\]

\[
BSF=\frac{D f_r}{2d}(1-\gamma^2)
\]

These are theoretical estimates under ideal rolling without slip. Actual measured peaks can shift because of slip, load, clearance, speed variation, geometry deviations, and signal-processing effects. The current implementation supports ball bearings only; roller-bearing kinematics will require a separate model.
