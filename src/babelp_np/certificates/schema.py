"""Versioned certificate schemas and provenance records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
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


def _deep_freeze(obj: Any) -> Any:
    """Recursively freeze mappings, lists, tuples, and sets into immutable forms.

    - dict / Mapping -> MappingProxyType of frozen items
    - list / tuple   -> tuple of frozen items
    - set / frozenset -> frozenset of frozen items
    - other values   -> returned unchanged (assumed immutable scalars)
    """
    if isinstance(obj, MappingProxyType):
        return MappingProxyType({k: _deep_freeze(v) for k, v in obj.items()})
    if isinstance(obj, dict):
        return MappingProxyType({k: _deep_freeze(v) for k, v in obj.items()})
    if isinstance(obj, Mapping) and not isinstance(obj, (str, bytes)):
        return MappingProxyType({k: _deep_freeze(v) for k, v in obj.items()})
    if isinstance(obj, (list, tuple)):
        return tuple(_deep_freeze(x) for x in obj)
    if isinstance(obj, (set, frozenset)):
        return frozenset(_deep_freeze(x) for x in obj)
    return obj


def _to_plain(obj: Any) -> Any:
    """Convert frozen structures back to plain JSON-serializable containers."""
    if isinstance(obj, MappingProxyType) or (
        isinstance(obj, Mapping) and not isinstance(obj, (str, bytes, dict))
    ):
        return {k: _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, dict):
        return {k: _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, tuple):
        return [_to_plain(x) for x in obj]
    if isinstance(obj, list):
        return [_to_plain(x) for x in obj]
    if isinstance(obj, frozenset):
        return sorted((_to_plain(x) for x in obj), key=lambda x: str(x))
    return obj


@dataclass(frozen=True)
class CertificateRecord:
    """Immutable provenance record for a verified (or rejected) certificate.

    The dataclass is frozen. Nested ``details`` is deeply frozen so no mutable
    nested object can be recovered or mutated through the record.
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
        object.__setattr__(self, "details", _deep_freeze(dict(self.details or {})))

    def to_dict(self) -> Dict[str, Any]:
        """Plain mutable dict snapshot for serialization (deterministic keys)."""
        return {
            "schema_version": self.schema_version,
            "format": self.format,
            "certificate_hash": self.certificate_hash,
            "instance_hash": self.instance_hash,
            "valid": self.valid,
            "checker_id": self.checker_id,
            "checker_version": self.checker_version,
            "verification_message": self.verification_message,
            "details": _to_plain(self.details),
            "steps_checked": self.steps_checked,
            "runtime_seconds": self.runtime_seconds,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @staticmethod
    def content_hash(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()
