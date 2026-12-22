# Hertzian Sphere-on-Flat Contact

## Scope

The initial contact solver implements the classical, frictionless, elastic Hertz solution for a sphere pressed against a flat half-space. It is an idealized point-contact verification model.

It is **not** a complete ball-to-raceway contact solution. A bearing ball and curved raceway generally form an elliptical contact patch and require both principal relative curvatures (or a validated bearing-contact formulation).

## Governing equations

For two isotropic elastic bodies:

\[
\frac{1}{E^*}=\frac{1-\nu_1^2}{E_1}+\frac{1-\nu_2^2}{E_2}
\]

For a sphere of radius \(R\) against a flat surface, the effective radius is \(R^*=R\). Under normal force \(F\), the circular contact radius is:

\[
a=\left(\frac{3FR}{4E^*}\right)^{1/3}
\]

The contact area and maximum Hertz pressure are:

\[
A=\pi a^2,\qquad p_0=\frac{3F}{2\pi a^2}
\]

The normal approach of the two bodies is:

\[
\delta=\frac{a^2}{R}
\]

## Assumptions and limitations

- Linear elasticity, homogeneous isotropic materials.
- Smooth, frictionless, non-conforming contact.
- Small deformation and contact radius much smaller than sphere radius.
- Quasi-static loading; no plasticity, roughness, residual stress, or lubrication film.
- Do not apply this sphere-on-flat result directly to a ball-raceway pair without accounting for groove curvature and elliptical contact.

## Verification case

For two identical idealized materials with \(E=210\,\mathrm{GPa}\), \(\nu=0.30\), a sphere radius of \(10\,\mathrm{mm}\), and a normal force of \(1000\,\mathrm{N}\), the expected values are approximately:

- \(E^*=115.385\,\mathrm{GPa}\)
- \(a=0.4021\,\mathrm{mm}\)
- \(p_0=2.953\,\mathrm{GPa}\)
- \(\delta=16.17\,\mu\mathrm{m}\)

These are equation-verification values for the idealized model, not a bearing rating or allowable stress.
