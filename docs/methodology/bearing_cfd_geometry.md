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
the mesh. Surface roles are assigned by evaluating points on the analytic OCC faces,
with a length-scaled tolerance; padded OCC bounding boxes are not used to infer ring
radii. The cut output maps are checked for complete Boolean results, and ambiguous or
unsupported boundary faces fail instead of being silently omitted.

The subtraction sphere radius is enlarged by `boolean_overlap_fraction=0.01` by
default, meaning the added radial distance is one percent of each rolling-element
radius, in metres. A configurable value up to 5% is accepted, but larger values
remove more lubricant volume and should be justified by a mesh study. The overlap
removes zero-clearance tangent singularities that caused the 3D mesher to report
intersecting segment/facet boundaries. It is a geometric regularization for this
envelope mesh, not physical contact, deformation, or lubricant-film thickness. The
mesh result records the fraction, per-element overlap in metres, and OCC fluid
volume.

The saved mesh is written to a temporary file and atomically moved into place only
after it is reopened and its physical groups, topology, volume-element count, and
positive finite `minSICN` quality are checked. Local integration tests on
Windows/Python 3.14.10 have generated and reopened
meshes with Gmsh 4.13.0, 4.13.1, and 5.0.0, checking physical-group membership and
topology. Published N0 GitHub Actions run
[51315509512](https://github.com/DucAnh1105-da/BearingEngineeringToolkit/actions/runs/51315509512)
passed on Gmsh 4.13.0 and 5.0.0, with 484 passed, 0 failed, and 0 skipped in each
job. This verifies the configured mesh tests in CI; Fluent import and solver
validation remain pending.

### N0 failure analysis

The original classifier compared cylinder bounding-box extents with a tolerance of
about `2e-8 m` for the synthetic case. OCC returned boxes expanded by about `1e-7 m`,
so both valid ring faces missed their radius checks. After correcting classification,
the real volume mesher exposed the second issue: rolling-element spheres were exactly
tangent to both cylindrical ring boundaries, producing a zero-clearance singularity
and a Gmsh 5 PLC segment/facet intersection error. Parametric surface evaluation and
the explicit 1% Boolean overlap address those two failures, respectively; the
overlap remains an artificial geometric regularization.

## Example

```python
from bearing_toolkit.geometry import build_bearing_cfd_layout

layout = build_bearing_cfd_layout(bearing)
print(layout.lubricant_domain.radial_gap_m)
for zone in layout.boundary_zones.zones:
    print(zone.name, zone.role, zone.motion_model)
```

## Limitations

The annular lubricant descriptor returned by the layout builder is an envelope; the
Gmsh function can create a preliminary meshed volume from it. The optional cage is
rejected until pocket and strut geometry is represented. Oil-feed and leakage paths
and raceway grooves are not generated.
This simplified geometry omits eccentricity, contact deformation, transient rolling
element motion, cage dynamics, cavitation, and air-oil interaction. The descriptors
are preparation metadata and do not establish a validated bearing CFD model.
