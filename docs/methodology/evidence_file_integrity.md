# Evidence-file integrity

The evidence-integrity utility fingerprints a case, mesh, monitor export, solver
log, or other regular file without requiring Ansys. It records the resolved file
path, byte count, and SHA-256 digest. Verification re-reads the file and reports
missing files, size changes, and checksum changes.

```python
from bearing_toolkit.cfd.evidence_integrity import (
    fingerprint_evidence_file,
    verify_evidence_file,
)

fingerprint = fingerprint_evidence_file("reports/rotor-torque.csv")
result = verify_evidence_file(fingerprint)
if not result.passed:
    raise RuntimeError(f"Evidence integrity check failed: {result}")
```

Paths are expanded and resolved when fingerprints are created. The record
therefore points to the same absolute location on the machine where it was
created; move a project and its evidence together only if the recorded path
remains valid, or create a new fingerprint at the destination.

SHA-256 detects accidental or deliberate content changes relative to the
recorded digest, but it does not establish who created a file, prove that
Fluent generated it, or prove that a solver run occurred. Store manifests and
fingerprints in a trusted, version-controlled or otherwise protected location.
The utility reads files in 1 MiB chunks and does not load large evidence files
entirely into memory.

This is an Ansys-independent integrity utility. It does not launch Fluent,
parse case files, or validate simulation physics.
