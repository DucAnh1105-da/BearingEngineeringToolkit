import json

from bearing_toolkit.cfd.evidence_integrity import (
    EvidenceFileFingerprint,
    EvidenceFileVerification,
)
from bearing_toolkit.simulation.export import export_simulation_report


def test_exports_evidence_fingerprint_and_verification(tmp_path) -> None:
    fingerprint = EvidenceFileFingerprint(
        path="/tmp/monitor.csv",
        size_bytes=12,
        sha256="a" * 64,
    )
    verification = EvidenceFileVerification(
        path=fingerprint.path,
        exists=True,
        size_matches=True,
        checksum_matches=True,
        expected_size_bytes=12,
        actual_size_bytes=12,
        expected_sha256=fingerprint.sha256,
        actual_sha256=fingerprint.sha256,
    )

    fingerprint_path = tmp_path / "fingerprint.json"
    verification_path = tmp_path / "verification.json"
    export_simulation_report(fingerprint, fingerprint_path)
    export_simulation_report(verification, verification_path)

    fingerprint_payload = json.loads(fingerprint_path.read_text(encoding="utf-8"))
    verification_payload = json.loads(verification_path.read_text(encoding="utf-8"))
    assert fingerprint_payload["report_type"] == "EvidenceFileFingerprint"
    assert fingerprint_payload["data"]["sha256"] == "a" * 64
    assert verification_payload["report_type"] == "EvidenceFileVerification"
    assert verification_payload["data"]["passed"] is True
