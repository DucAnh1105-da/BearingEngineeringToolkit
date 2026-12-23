from hashlib import sha256

import pytest

from bearing_toolkit.cfd.evidence_integrity import (
    EvidenceFileFingerprint,
    fingerprint_evidence_file,
    verify_evidence_file,
)


def test_fingerprint_matches_known_sha256_and_size(tmp_path) -> None:
    evidence = tmp_path / "monitor.csv"
    content = b"iteration,torque_nm\n1,0.12\n2,0.121\n"
    evidence.write_bytes(content)

    fingerprint = fingerprint_evidence_file(evidence)

    assert fingerprint.path == str(evidence.resolve())
    assert fingerprint.size_bytes == len(content)
    assert fingerprint.sha256 == sha256(content).hexdigest()


def test_verification_passes_for_unchanged_file(tmp_path) -> None:
    evidence = tmp_path / "case.dat"
    evidence.write_bytes(b"case evidence")
    fingerprint = fingerprint_evidence_file(evidence)

    result = verify_evidence_file(fingerprint)

    assert result.passed
    assert result.exists
    assert result.size_matches
    assert result.checksum_matches


def test_verification_detects_modified_file(tmp_path) -> None:
    evidence = tmp_path / "mesh.msh.h5"
    evidence.write_bytes(b"original mesh")
    fingerprint = fingerprint_evidence_file(evidence)
    evidence.write_bytes(b"modified mesh")

    result = verify_evidence_file(fingerprint)

    assert result.exists
    assert not result.passed
    assert not result.checksum_matches


def test_verification_detects_missing_file(tmp_path) -> None:
    evidence = tmp_path / "solver.log"
    evidence.write_text("completed", encoding="utf-8")
    fingerprint = fingerprint_evidence_file(evidence)
    evidence.unlink()

    result = verify_evidence_file(fingerprint)

    assert not result.exists
    assert not result.passed
    assert result.actual_sha256 is None


def test_fingerprint_rejects_directories_and_missing_paths(tmp_path) -> None:
    with pytest.raises(ValueError, match="regular file"):
        fingerprint_evidence_file(tmp_path)
    with pytest.raises(FileNotFoundError):
        fingerprint_evidence_file(tmp_path / "missing.dat")


@pytest.mark.parametrize("value", ["", " ", None, 12])
def test_fingerprint_rejects_invalid_path_values(value) -> None:
    with pytest.raises(ValueError):
        fingerprint_evidence_file(value)


@pytest.mark.parametrize(
    ("path", "size", "digest"),
    [
        ("", 0, "0" * 64),
        ("file.dat", -1, "0" * 64),
        ("file.dat", True, "0" * 64),
        ("file.dat", 0, "A" * 64),
        ("file.dat", 0, "bad"),
    ],
)
def test_fingerprint_record_rejects_invalid_values(path, size, digest) -> None:
    with pytest.raises(ValueError):
        EvidenceFileFingerprint(path, size, digest)


def test_verification_rejects_untyped_fingerprint() -> None:
    with pytest.raises(TypeError, match="EvidenceFileFingerprint"):
        verify_evidence_file("not-a-fingerprint")
