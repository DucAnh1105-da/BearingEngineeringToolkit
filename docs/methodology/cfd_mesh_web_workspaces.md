# CFD and Mesh Web Workspaces

## Scope

The web workspaces add a browser UI over the FastAPI service for mesh inspection,
mesh-quality screening, refinement planning, analytical CFD benchmarks, boundary
metadata validation and analysis of solver-exported CSV fields.

The browser frontend is static. The Python API performs deterministic calculations
and file inspection. It does not launch a licensed solver or claim to produce a CFD
solution.

## Mesh workflow

1. Upload a supported MSH, VTU, VTK, UNV or Abaqus INP file.
2. The API reads it with meshio, reports node/element counts, cell types, field
   physical-group metadata and coordinate bounds.
3. The viewer renders a bounded wireframe preview. Drag rotates the model and the
   mouse wheel zooms it.
4. Tetrahedral and triangular cells receive normalized edge/volume or area/edge
   quality descriptors. A histogram is returned for supported cells.
5. The refinement planner proposes a sequence of global characteristic sizes.
   Optional first-layer height is estimated from the formula y1 = y_plus * nu / u_tau.
4. The Gmsh generation endpoint creates a straight circular pipe volume mesh in MSH
   or GAMBIT Neutral format, with named inlet, outlet, wall and fluid groups. The
   browser downloads the generated file; it can then be uploaded for inspection.

The quality descriptors are not substitutes for solver-specific skewness,
orthogonal quality, scaled Jacobian or high-order element Jacobian checks. Hexahedra,
prisms, pyramids and other unsupported cells are counted but are not assigned
invented quality values. File coordinates retain their original units.

Uploads are limited to 20 MiB and previews are bounded to 2,500 nodes and 3,500
elements. The API does not persist uploaded meshes. Generated mesh files are held in a temporary directory and removed after the response is sent.

## CFD workflow

### Analytical reference calculations

- Laminar circular-pipe flow uses Hagen–Poiseuille pressure loss and reports the
  Reynolds number. It returns no laminar pressure-drop estimate when the configured
  Reynolds screening limit is exceeded.
- Rotating-gap flow uses a concentric narrow-gap Couette approximation to estimate
  wall shear and viscous dissipation.

These reduced-order calculations are reference estimates, not numerical CFD output.

### Case preflight

The case validator checks unique boundary names, inlet/outlet roles, wall role and
rotating-wall speed metadata. It records steady/transient and laminar/turbulence
choices and reports review warnings. It does not write a Fluent case file or prove
that a solver accepted the settings.

### Solver execution boundary

The solver capabilities endpoint reports whether PyFluent can be imported in the
current runtime. Execution is deliberately disabled on the hosted API: GitHub Pages
and the Render service do not provide the user's local Ansys installation or license.
A production solver workflow requires a separately authenticated local agent running
on a workstation with a validated Fluent installation. Never expose a generic
unauthenticated command-execution endpoint to the public API.

### Post-processing

The CFD CSV analyzer accepts pressure_pa, velocity_x_m_s, velocity_y_m_s and
velocity_z_m_s columns, calculates sample-level pressure and velocity magnitude
statistics and returns a bounded sample preview. Optional x_m and y_m columns enable
a spatial sample scatter plot with velocity vectors; optional z_m and temperature_k
are retained in the preview/statistics. If boundary_role labels include inlet and
outlet, sample-mean pressure drop is reported. Results are not volume-weighted; the
service does not reconstruct contours or interpolate a spatial field. Pressure
reference and field location (cell or node) must be documented by the solver export.

## API endpoints

- POST /api/v1/mesh/inspect — multipart mesh upload.
- POST /api/v1/mesh/generate — generate a circular-pipe MSH or GAMBIT Neutral mesh.
- POST /api/v1/mesh/refinement-plan — mesh sizing and optional first-layer plan.
- POST /api/v1/cfd/pipe/analyze — laminar pipe reference calculation.
- POST /api/v1/cfd/rotating-gap/analyze — narrow-gap Couette estimate.
- POST /api/v1/cfd/case/validate — boundary metadata preflight.
- POST /api/v1/cfd/results/analyze — exported field CSV statistics.
- GET /api/v1/cfd/solver/capabilities — runtime capability disclosure.

## Verification

The API tests create a synthetic tetrahedral VTU mesh, inspect its quality and
preview, exercise refinement planning and analytical calculations, validate CFD
case metadata, and upload a small field CSV. Passing these tests validates the
implemented API behavior; it does not validate a real Fluent solve, a production
mesh workflow or grid independence.


## Grid-convergence calculation

The three-grid endpoint requires coarse, medium and fine characteristic sizes in
strictly decreasing order and the corresponding scalar results. It checks for
monotonic convergence, estimates observed order from the two refinement ratios,
calculates a Richardson-extrapolated fine result, and reports fine/medium GCI using
the supplied safety factor. Oscillatory or non-monotonic data are reported without
a standard GCI value. The scalar quantity must be consistently defined and extracted
from converged solver runs; GCI does not replace residual, conservation, mesh-quality
or physical-model validation.


## Generated mesh scope

The first browser-driven generator is intentionally limited to a straight circular
pipe. It is suitable for exercising the Gmsh-to-Fluent mesh path and boundary-zone
naming, not for representing a complete bearing lubricant domain. The endpoint caps
diameter, length and target size, but users must still inspect mesh convergence,
near-wall resolution and Fluent import compatibility on their own solver installation.
