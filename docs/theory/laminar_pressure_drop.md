# Laminar Pressure Drop in a Circular Oil-Feed Passage

## Scope

This model estimates the frictional pressure loss in a straight, constant-diameter circular oil-feed passage. It is a hand-checkable analytical baseline for later CFD verification, not a complete bearing lubrication model.

## Governing equations

For a circular passage of diameter $D$, cross-sectional area is

\[
A = \frac{\pi D^2}{4},
\qquad
V = \frac{Q}{A}.
\]

The Reynolds number is

\[
Re = \frac{\rho V D}{\mu}.
\]

For steady, fully developed laminar flow of a Newtonian fluid in a straight circular tube, the Hagen–Poiseuille pressure drop is

\[
\Delta p = \frac{128\mu LQ}{\pi D^4}.
\]

The wall shear stress is

\[
\tau_w = \frac{\Delta p D}{4L}.
\]

## Validity conditions

- Straight, rigid, circular tube with constant diameter.
- Steady, incompressible, Newtonian flow.
- Constant fluid properties and fully developed laminar flow.
- The implementation screens for $Re < 2300$, using the conventional pipe-flow threshold as a practical guard. The laminar-to-transition boundary depends on disturbances and inlet conditions; 2300 is not a universal physical discontinuity.

## Excluded effects

Entrance and exit losses, elbows, fittings, roughness effects, elevation changes, temperature-dependent viscosity, cavitation, aeration, rotating walls, and bearing-film geometry are not included.

## Verification

The test suite compares the implementation directly with the Hagen–Poiseuille equation, checks the zero-flow limit, verifies wall shear stress, and confirms that the model rejects a flow rate at the selected transition threshold.

## CFD role

A future Fluent model of a straight oil-feed tube can be compared against this analytical pressure loss before the geometry is embedded into a bearing housing or coupled to rotating components.
