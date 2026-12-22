# Software Architecture

The project uses a **modular monolith with external simulation processes**: one Python repository, independent internal modules, and optional external solver integrations.

## Data flow

User Interface / CLI -> Application Services -> Analytical Engine, CAD/Meshing, or Simulation Adapters -> Post-processing and Validation -> Plots, Exports, Reports.

## Design rules

1. Keep engineering equations outside GUI code.
2. Use SI units internally.
3. Validate inputs at module boundaries.
4. Record assumptions and solver settings with every result.
5. Keep raw solver files separate from lightweight exports.
6. Do not import optional dependencies at package import time.
7. Long-running solver jobs must not block the GUI thread.

V0.2 provides immutable bearing-geometry and isotropic-material data models. It does not calculate bearing loads, contact stresses, fatigue life, or solver results.
