"""Certificate verification interface — generation is separate from verification.

Solver-reported UNSAT is never promoted to verified without independent evidence.

Instance identity is always derived from the supplied CNFFormula. Caller-supplied
instance_hash values are treated only as claims to be checked, never as proof of
formula identity.
"""

from __future__ import annotations

import hashlib
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from babelp_np.sat.formula import CNFFormula
from .schema import (
    CertificateFormat,
    CertificateRecord,
    CERTIFICATE_SCHEMA_VERSION,
)
from .drat import (
    DRATChecker,
    parse_drat,
    DRATCheckResult,
    ProofProfile,
)


def _instance_hash(formula: CNFFormula) -> str:
    """SHA-256 of the canonical formula encoding — sole source of instance identity."""
    payload = json.dumps(formula.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cert_hash(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class CertificateGenerationRequest:
    """Request that a solver emit a certificate (generation only, not verification)."""

    format: CertificateFormat = CertificateFormat.DRAT
    instance_hash: str = ""
    solver_id: str = ""
    solver_version: str = ""
    options: Dict[str, Any] = field(default_factory=dict)


class CertificateVerifier(ABC):
    @abstractmethod
    def verify(
        self,
        formula: CNFFormula,
        certificate_payload: str,
        *,
        claimed_instance_hash: str = "",
    ) -> CertificateRecord:
        ...


class DRATCertificateVerifier(CertificateVerifier):
    """Independent DRAT/DRUP verifier bound to the actual formula."""

    def __init__(self, profile: ProofProfile = ProofProfile.DRAT) -> None:
        self.profile = profile

    def verify(
        self,
        formula: CNFFormula,
        certificate_payload: str,
        *,
        claimed_instance_hash: str = "",
    ) -> CertificateRecord:
        t0 = time.perf_counter()
        cert_h = _cert_hash(certificate_payload)
        computed_hash = _instance_hash(formula)

        if claimed_instance_hash and claimed_instance_hash != computed_hash:
            return CertificateRecord(
                schema_version=CERTIFICATE_SCHEMA_VERSION,
                format=self.profile.value,
                certificate_hash=cert_h,
                instance_hash=computed_hash,
                valid=False,
                checker_id=DRATChecker.checker_id,
                checker_version=DRATChecker.checker_version,
                verification_message=(
                    f"Claimed instance_hash does not match formula: "
                    f"claimed={claimed_instance_hash}, computed={computed_hash}"
                ),
                steps_checked=0,
                runtime_seconds=time.perf_counter() - t0,
                details={
                    "claimed_instance_hash": claimed_instance_hash,
                    "computed_instance_hash": computed_hash,
                },
            )

        try:
            cert = parse_drat(certificate_payload)
        except ValueError as e:
            return CertificateRecord(
                schema_version=CERTIFICATE_SCHEMA_VERSION,
                format=self.profile.value,
                certificate_hash=cert_h,
                instance_hash=computed_hash,
                valid=False,
                checker_id=DRATChecker.checker_id,
                checker_version=DRATChecker.checker_version,
                verification_message=f"Malformed certificate: {e}",
                steps_checked=0,
                runtime_seconds=time.perf_counter() - t0,
            )

        result: DRATCheckResult = DRATChecker().check(
            formula, cert, profile=self.profile
        )
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=self.profile.value,
            certificate_hash=cert.content_hash(),
            instance_hash=computed_hash,
            valid=result.valid,
            checker_id=DRATChecker.checker_id,
            checker_version=DRATChecker.checker_version,
            verification_message=result.message,
            details=result.to_dict(),
            steps_checked=result.steps_checked,
            runtime_seconds=result.runtime_seconds,
        )


SUPPORTED_FORMATS = frozenset(
    {
        CertificateFormat.DRAT,
        CertificateFormat.DRUP,
    }
)


def verify_certificate(
    formula: CNFFormula,
    payload: str,
    *,
    format: CertificateFormat | str = CertificateFormat.DRAT,
    instance_hash: str = "",
    expected_instance_hash: Optional[str] = None,
) -> CertificateRecord:
    """Verify payload against formula under the requested format.

    Instance identity is always hash(formula). Parameters:
      - instance_hash: optional claim; must equal hash(formula) if provided.
      - expected_instance_hash: compared to hash(formula), never to instance_hash.

    A forged instance_hash cannot produce a valid record.
    """
    if isinstance(format, str):
        try:
            format = CertificateFormat(format.lower())
        except ValueError:
            format = CertificateFormat.UNKNOWN

    computed_hash = _instance_hash(formula)
    cert_h = _cert_hash(payload)
    fmt_value = (
        format.value if isinstance(format, CertificateFormat) else str(format)
    )

    if instance_hash and instance_hash != computed_hash:
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=fmt_value,
            certificate_hash=cert_h,
            instance_hash=computed_hash,
            valid=False,
            checker_id="none",
            checker_version=CERTIFICATE_SCHEMA_VERSION,
            verification_message=(
                f"Claimed instance_hash does not match formula: "
                f"claimed={instance_hash}, computed={computed_hash}"
            ),
            details={
                "claimed_instance_hash": instance_hash,
                "computed_instance_hash": computed_hash,
            },
        )

    if expected_instance_hash is not None and expected_instance_hash != computed_hash:
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=fmt_value,
            certificate_hash=cert_h,
            instance_hash=computed_hash,
            valid=False,
            checker_id="none",
            checker_version=CERTIFICATE_SCHEMA_VERSION,
            verification_message=(
                f"Instance hash mismatch: expected {expected_instance_hash}, "
                f"got {computed_hash}"
            ),
            details={
                "expected_instance_hash": expected_instance_hash,
                "computed_instance_hash": computed_hash,
            },
        )

    if format not in SUPPORTED_FORMATS:
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=fmt_value,
            certificate_hash=cert_h,
            instance_hash=computed_hash,
            valid=False,
            checker_id="none",
            checker_version=CERTIFICATE_SCHEMA_VERSION,
            verification_message=(
                f"Unsupported certificate format: {fmt_value}. "
                f"Supported: {[f.value for f in SUPPORTED_FORMATS]}"
            ),
        )

    if format == CertificateFormat.DRUP:
        profile = ProofProfile.DRUP
    else:
        profile = ProofProfile.DRAT

    return DRATCertificateVerifier(profile=profile).verify(
        formula, payload, claimed_instance_hash=""
    )


def record_certificate_provenance(record: CertificateRecord) -> Dict[str, Any]:
    """Stable provenance dict. role is always 'verification'."""
    return {
        "certificate_schema_version": record.schema_version,
        "certificate_format": record.format,
        "certificate_hash": record.certificate_hash,
        "instance_hash": record.instance_hash,
        "valid": record.valid,
        "checker_id": record.checker_id,
        "checker_version": record.checker_version,
        "verification_message": record.verification_message,
        "steps_checked": record.steps_checked,
        "runtime_seconds": record.runtime_seconds,
        "role": "verification",
    }
