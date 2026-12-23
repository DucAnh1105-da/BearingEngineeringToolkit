# SPDX-License-Identifier: Apache-2.0
"""SHA-256 fingerprints and verification for simulation evidence files."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


@dataclass(frozen=True, slots=True)
class EvidenceFileFingerprint:
    """Portable metadata used to detect missing or modified evidence files."""

    path: str
    size_bytes: int
    sha256: str

    def __post_init__(self) -> None:
        if not isinstance(self.path, str) or not self.path.strip():
            raise ValueError("path must be a non-empty string")
        if (
            isinstance(self.size_bytes, bool)
            or not isinstance(self.size_bytes, int)
            or self.size_bytes < 0
        ):
            raise ValueError("size_bytes must be a non-negative integer")
        if (
            not isinstance(self.sha256, str)
            or len(self.sha256) != 64
            or any(character not in "0123456789abcdef" for character in self.sha256)
        ):
            raise ValueError("sha256 must be a lowercase 64-character hexadecimal digest")


@dataclass(frozen=True, slots=True)
class EvidenceFileVerification:
    """Result of checking an evidence file against its recorded fingerprint."""

    path: str
    exists: bool
    size_matches: bool
    checksum_matches: bool
    expected_size_bytes: int
    actual_size_bytes: int | None
    expected_sha256: str
    actual_sha256: str | None

    @property
    def passed(self) -> bool:
        """Return true only when the file exists and both integrity checks pass."""
        return self.exists and self.size_matches and self.checksum_matches


def fingerprint_evidence_file(path: str | Path) -> EvidenceFileFingerprint:
    """Calculate a SHA-256 fingerprint for one regular evidence file.

    The stored path is expanded and resolved to an absolute path so later
    verification is independent of the caller's working directory.
    """
    if not isinstance(path, (str, Path)) or not str(path).strip():
        raise ValueError("path must be a non-empty string or Path")
    source = Path(path).expanduser().resolve()
    if not source.exists():
        raise FileNotFoundError(source)
    if not source.is_file():
        raise ValueError(f"evidence path is not a regular file: {source}")

    digest = sha256()
    size_bytes = 0
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size_bytes += len(chunk)
            digest.update(chunk)
    return EvidenceFileFingerprint(
        path=str(source),
        size_bytes=size_bytes,
        sha256=digest.hexdigest(),
    )


def verify_evidence_file(
    fingerprint: EvidenceFileFingerprint,
) -> EvidenceFileVerification:
    """Re-hash a file and report missing, size, or checksum mismatches."""
    if not isinstance(fingerprint, EvidenceFileFingerprint):
        raise TypeError("fingerprint must be an EvidenceFileFingerprint")
    source = Path(fingerprint.path)
    try:
        actual = fingerprint_evidence_file(source)
    except FileNotFoundError:
        return EvidenceFileVerification(
            path=fingerprint.path,
            exists=False,
            size_matches=False,
            checksum_matches=False,
            expected_size_bytes=fingerprint.size_bytes,
            actual_size_bytes=None,
            expected_sha256=fingerprint.sha256,
            actual_sha256=None,
        )
    return EvidenceFileVerification(
        path=fingerprint.path,
        exists=True,
        size_matches=actual.size_bytes == fingerprint.size_bytes,
        checksum_matches=actual.sha256 == fingerprint.sha256,
        expected_size_bytes=fingerprint.size_bytes,
        actual_size_bytes=actual.size_bytes,
        expected_sha256=fingerprint.sha256,
        actual_sha256=actual.sha256,
    )
