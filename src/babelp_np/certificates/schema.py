"""Versioned certificate schemas and provenance records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict, fields
from enum import Enum
from types import MappingProxyType
from typing import Any, Dict, Mapping, Optional

CERTIFICATE_SCHEMA_VERSION = "0.2.0"


class CertificateFormat(str, Enum):
    DRAT = "drat"
    DRUP = "drup"
    LRAT = "lrat"
    EXHAUSTIVE = "exhaustive"
    UNKNOWN = "unknown"


class CertificateSchemaVersion(str, Enum):
    V0_2_0 = "0.2.0"


def _freeze_mapping(d: Mapping[str, Any]) -> Mapping[str, Any]:
    """Recursively freeze dicts into MappingProxyType for shallow immutability."""
    frozen: Dict[str, Any] = {}
    for k, v in d.items():
        if isinstance(v, dict):
            frozen[k] = _freeze_mapping(v)
        elif isinstance(v, list):
            frozen[k] = tuple(
                _freeze_mapping(x) if isinstance(x, dict) else x for x in v
            )
        else:
            frozen[k] = v
    return MappingProxyType(frozen)


@dataclass(frozen=True)
class CertificateRecord:
    """Immutable provenance record for a verified (or rejected) certificate.

    The dataclass is frozen. Nested ``details`` is stored as a MappingProxyType
    (and nested dicts/lists are recursively frozen) so callers cannot mutate
    provenance after construction.
    """

    schema_version: str = CERTIFICATE_SCHEMA_VERSION
    format: str = CertificateFormat.UNKNOWN.value
    certificate_hash: str = ""
    instance_hash: str = ""
    valid: bool = False
    checker_id: str = ""
    checker_version: str = ""
    verification_message: str = ""
    details: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    steps_checked: int = 0
    runtime_seconds: Optional[float] = None

    def __post_init__(self) -> None:
        raw = self.details
        if not isinstance(raw, MappingProxyType):
            object.__setattr__(self, "details", _freeze_mapping(dict(raw or {})))

    def to_dict(self) -> Dict[str, Any]:
        """Return a plain (mutable) dict snapshot for serialization."""
        d = {
            "schema_version": self.schema_version,
            "format": self.format,
            "certificate_hash": self.certificate_hash,
            "instance_hash": self.instance_hash,
            "valid": self.valid,
            "checker_id": self.checker_id,
            "checker_version": self.checker_version,
            "verification_message": self.verification_message,
            "details": json.loads(json.dumps(dict(self.details))),
            "steps_checked": self.steps_checked,
            "runtime_seconds": self.runtime_seconds,
        }
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @staticmethod
    def content_hash(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()
