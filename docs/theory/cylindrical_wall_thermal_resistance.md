# Steady Radial Heat Transfer Through a Cylindrical Wall

The first thermal module models one-dimensional steady heat flow through a cylindrical wall with convection on both sides.

## Thermal resistance network

For inner radius \(r_i\), outer radius \(r_o\), length \(L\), wall conductivity \(k\), and convection coefficients \(h_i\), \(h_o\):

\[
R_{conv,i}=\frac{1}{h_i 2\pi r_i L}
\]

\[
R_{cond}=\frac{\ln(r_o/r_i)}{2\pi k L}
\]

\[
R_{conv,o}=\frac{1}{h_o 2\pi r_o L}
\]

\[
Q=\frac{T_{\infty,i}-T_{\infty,o}}
{R_{conv,i}+R_{cond}+R_{conv,o}}
\]

A positive \(Q\) means heat flows from the inner fluid to the outer fluid.

## Limitations

This is a generic cylindrical-wall thermal-resistance calculation, not a complete bearing thermal model. It does not calculate bearing frictional heat generation, rolling-contact heat partition, lubricant flow, radiation, axial heat transfer, contact resistance, or temperature-dependent properties.
