# Simplified Bearing Assembly Geometry

The initial CAD layout uses two annular cylindrical rings and equally spaced spherical rolling elements. The inner and outer cylindrical ring surfaces are tangent to the balls.

Let \(D_m\) be the rolling-element pitch diameter and \(D_w\) the ball diameter:

\[
r_m=\frac{D_m}{2},\qquad r_w=\frac{D_w}{2}
\]

\[
r_{i,o}=r_m-r_w,\qquad r_{o,i}=r_m+r_w
\]

The ball-center coordinates for \(Z\) equally spaced elements are:

\[
x_j=r_m\cos\left(\frac{2\pi j}{Z}\right),\quad
y_j=r_m\sin\left(\frac{2\pi j}{Z}\right),\quad
z_j=\frac{B}{2}
\]

The generator checks that the inner-ring and outer-ring radial thicknesses remain positive.

## Important limitations

This is a **simplified visualization and meshing geometry**, not a true rolling-bearing CAD model. It omits raceway groove curvature, cage, seals, fillets, internal clearance, and realistic contact patches. The resulting point-tangent interfaces are not suitable for quantitative contact-stress prediction. Use manufacturer drawings or a separately validated parametric raceway model for physical simulation.
