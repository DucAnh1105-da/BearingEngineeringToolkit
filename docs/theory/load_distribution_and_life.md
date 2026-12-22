# Rolling-Element Load Distribution and Basic Rating Life

## Simplified radial load distribution

For a bearing with equally spaced rolling elements and zero nominal contact angle, the initial approximation assumes:

\[
Q_j = Q_{\max}\,\max(\cos\theta_j,0)^{3/2}
\]

where \(\theta_j\) is the angular position of element \(j\) relative to the applied radial-load direction.

Radial equilibrium gives:

\[
F_r=\sum_j Q_j\max(\cos\theta_j,0)
\]

Therefore:

\[
Q_{\max}=\frac{F_r}{\sum_j\max(\cos\theta_j,0)^{5/2}}
\]

This formulation is a zero-clearance, pure-radial-load approximation. It neglects ring flexibility, internal clearance, centrifugal effects, misalignment, and detailed contact-angle changes.

## Basic rating life

The basic rating life relationship is:

\[
L_{10}=\left(\frac{C}{P}\right)^p
\quad\text{million revolutions}
\]

with \(p=3\) for ball bearings and \(p=10/3\) for roller bearings.

At rotational speed \(n\) in rpm:

\[
L_{10h}=\frac{10^6L_{10}}{60n}
\]

This is the basic rating life only. Reliability, lubrication, contamination, fatigue-limit, and other modified-life factors are not included. The calculation requires manufacturer-specified dynamic load rating \(C\) and a justified equivalent dynamic load \(P\); neither should be guessed from geometry alone.

## Verification policy

Tests verify radial equilibrium for the simplified load model and known algebraic life cases. They do not validate the assumptions for a real bearing assembly.
