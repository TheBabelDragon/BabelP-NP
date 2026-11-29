"""Certificate verification interface — generation is separate from verification.

Solver-reported UNSAT is never promoted to verified without independent evidence.
"""

from __future__ import annotations

import hashlib
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Sequence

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
)


def _instance_hash(formula: CNFFormula) -> str:
    payload = json.dumps(formula.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cert_hash(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class CertificateGenerationRequest:
    """Request that a solver (future CDCL) emit a certificate.

    Generation is deliberately separated from verification: solvers may produce
    certificates; only an independent checker may promote them to verified.
    """

    format: CertificateFormat = CertificateFormat.DRAT
    instance_hash: str = ""
    solver_id: str = ""
    solver_version: str = ""
    options: Dict[str, Any] = field(default_factory=dict)


class CertificateVerifier(ABC):
    """Protocol for independent certificate verifiers."""

    @abstractmethod
    def verify(
        self,
        formula: CNFFormula,
        certificate_payload: str,
        *,
        instance_hash: str = "",
    ) -> CertificateRecord:
        ...


class DRATCertificateVerifier(CertificateVerifier):
    """Independent DRAT verifier."""

    def verify(
        self,
        formula: CNFFormula,
        certificate_payload: str,
        *,
        instance_hash: str = "",
    ) -> CertificateRecord:
        t0 = time.perf_counter()
        cert_h = _cert_hash(certificate_payload)
        inst_h = instance_hash or _instance_hash(formula)

        try:
            cert = parse_drat(certificate_payload, max_var=formula.num_vars)
        except ValueError as e:
            return CertificateRecord(
                schema_version=CERTIFICATE_SCHEMA_VERSION,
                format=CertificateFormat.DRAT.value,
                certificate_hash=cert_h,
                instance_hash=inst_h,
                valid=False,
                checker_id=DRATChecker.checker_id,
                checker_version=DRATChecker.checker_version,
                verification_message=f"Malformed certificate: {e}",
                steps_checked=0,
                runtime_seconds=time.perf_counter() - t0,
            )

        result: DRATCheckResult = DRATChecker().check(formula, cert)
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=CertificateFormat.DRAT.value,
            certificate_hash=cert.content_hash(),
            instance_hash=inst_h,
            valid=result.valid,
            checker_id=DRATChecker.checker_id,
            checker_version=DRATChecker.checker_version,
            verification_message=result.message,
            details=result.to_dict(),
            steps_checked=result.steps_checked,
            runtime_seconds=result.runtime_seconds,
        )


# Formats with a real independent checker in this repository.
SUPPORTED_FORMATS = frozenset(
    {
        CertificateFormat.DRAT,
        CertificateFormat.DRUP,  # DRUP is DRAT without essential RAT use; same checker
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
    """Dispatch to the appropriate independent checker.

    Never promotes solver-reported UNSAT. LRAT and unknown formats are rejected
    until a dedicated checker exists.
    """
    if isinstance(format, str):
        try:
            format = CertificateFormat(format.lower())
        except ValueError:
            format = CertificateFormat.UNKNOWN

    inst_h = instance_hash or _instance_hash(formula)
    cert_h = _cert_hash(payload)

    if expected_instance_hash is not None and expected_instance_hash != inst_h:
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=format.value if isinstance(format, CertificateFormat) else str(format),
            certificate_hash=cert_h,
            instance_hash=inst_h,
            valid=False,
            checker_id="none",
            checker_version=CERTIFICATE_SCHEMA_VERSION,
            verification_message=(
                f"Instance hash mismatch: expected {expected_instance_hash}, "
                f"got {inst_h}"
            ),
            details={
                "expected_instance_hash": expected_instance_hash,
                "actual_instance_hash": inst_h,
            },
        )

    if format not in SUPPORTED_FORMATS:
        return CertificateRecord(
            schema_version=CERTIFICATE_SCHEMA_VERSION,
            format=format.value if isinstance(format, CertificateFormat) else str(format),
            certificate_hash=cert_h,
            instance_hash=inst_h,
            valid=False,
            checker_id="none",
            checker_version=CERTIFICATE_SCHEMA_VERSION,
            verification_message=(
                f"Unsupported certificate format: {format.value if isinstance(format, CertificateFormat) else format}. "
                f"Supported: {[f.value for f in SUPPORTED_FORMATS]}"
            ),
        )

    return DRATCertificateVerifier().verify(
        formula, payload, instance_hash=inst_h
    )


def record_certificate_provenance(record: CertificateRecord) -> Dict[str, Any]:
    """Stable provenance dict suitable for experiment manifests.

    Distinguishes verification (checker_id/version, valid) from any generation
    metadata the caller may attach separately.
    """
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
        "role": "verification",  # never confused with generation
    }
