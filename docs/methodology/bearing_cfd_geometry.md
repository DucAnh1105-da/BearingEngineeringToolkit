# Bearing-Specific CFD Geometry Descriptors

## Scope

`build_bearing_cfd_layout()` converts user-supplied `BearingGeometry` dimensions into
ring envelopes, spherical rolling-element descriptors, an annular lubricant envelope,
and a named boundary-zone registry. A cage envelope can be supplied explicitly. All
dimensions use metres and assembly coordinates use the bearing axis as the z axis.

The layout checks radial and axial fit, rolling-element clearances, cage pocket count,
and unique solver zone names. The registry labels inner-ring motion as prescribed or
stationary, keeps the outer ring stationary by default, and marks rolling-element and
cage motion unresolved. It does not infer rotation speed or rolling-element kinematics.

`prepare_bearing_cfd_mesh()` validates a `.msh` output target, records the registered
physical-zone names, and applies an optional local sizing factor to rolling-element
surfaces. It returns a preparation plan with `generated=False`. The optional
`generate_bearing_cfd_mesh()` function uses Gmsh OpenCASCADE to create a single-phase
annular fluid volume, subtract the rolling-element envelopes, and mesh the oil domain
with named inner-ring, outer-ring, rolling-element, and fluid groups. It returns the
cell count and output path; it does not launch Fluent or verify that a solver accepts
the mesh.

## Example

```python
from bearing_toolkit.geometry import build_bearing_cfd_layout

layout = build_bearing_cfd_layout(bearing)
print(layout.lubricant_domain.radial_gap_m)
for zone in layout.boundary_zones.zones:
    print(zone.name, zone.role, zone.motion_model)
```

## Limitations

The annular lubricant descriptor is an envelope, not a meshed fluid volume. Mesh
generation subtracts rolling-element spheres, but the optional cage is rejected until
pocket and strut geometry is represented. Oil-feed and leakage paths and raceway
grooves are not generated.
This simplified geometry omits eccentricity, contact deformation, transient rolling
element motion, cage dynamics, cavitation, and air-oil interaction. The descriptors
are preparation metadata and do not establish a validated bearing CFD model.
