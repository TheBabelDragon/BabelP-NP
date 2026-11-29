"""UNSAT certificate infrastructure — generation interfaces and independent verification.

DRAT (Delete Resolution Asymmetric Tautology) is the primary certificate format.
Solver-reported UNSAT is never promoted to verified without independent evidence.
"""

from .schema import (
    CertificateFormat,
    CertificateSchemaVersion,
    CertificateRecord,
    CERTIFICATE_SCHEMA_VERSION,
)
from .drat import (
    DRATCertificate,
    DRATChecker,
    DRATCheckResult,
    parse_drat,
    serialize_drat,
)
from .interface import (
    CertificateVerifier,
    CertificateGenerationRequest,
    verify_certificate,
    record_certificate_provenance,
)

__all__ = [
    "CertificateFormat",
    "CertificateSchemaVersion",
    "CertificateRecord",
    "CERTIFICATE_SCHEMA_VERSION",
    "DRATCertificate",
    "DRATChecker",
    "DRATCheckResult",
    "parse_drat",
    "serialize_drat",
    "CertificateVerifier",
    "CertificateGenerationRequest",
    "verify_certificate",
    "record_certificate_provenance",
]
