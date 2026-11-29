"""UNSAT certificate infrastructure — generation interfaces and independent verification.

DRAT (Deletion Resolution Asymmetric Tautology) is the primary certificate format.
DRUP is the RUP-only profile (RAT-only additions are rejected under DRUP).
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
    DRATLine,
    ProofProfile,
    parse_drat,
    serialize_drat,
    check_drat,
    check_drup,
    validate_certificate_structure,
    validate_formula,
    resolve_profile,
)
from .interface import (
    CertificateVerifier,
    CertificateGenerationRequest,
    verify_certificate,
    record_certificate_provenance,
    SUPPORTED_FORMATS,
)

__all__ = [
    "CertificateFormat",
    "CertificateSchemaVersion",
    "CertificateRecord",
    "CERTIFICATE_SCHEMA_VERSION",
    "DRATCertificate",
    "DRATChecker",
    "DRATCheckResult",
    "DRATLine",
    "ProofProfile",
    "parse_drat",
    "serialize_drat",
    "check_drat",
    "check_drup",
    "validate_certificate_structure",
    "validate_formula",
    "resolve_profile",
    "CertificateVerifier",
    "CertificateGenerationRequest",
    "verify_certificate",
    "record_certificate_provenance",
    "SUPPORTED_FORMATS",
]
