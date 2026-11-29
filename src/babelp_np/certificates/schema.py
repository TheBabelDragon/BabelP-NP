"""Versioned certificate schemas and provenance records."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional

CERTIFICATE_SCHEMA_VERSION = "0.2.0"


class CertificateFormat(str, Enum):
    DRAT = "drat"
    DRUP = "drup"
    LRAT = "lrat"
    EXHAUSTIVE = "exhaustive"
    UNKNOWN = "unknown"


class CertificateSchemaVersion(str, Enum):
    V0_2_0 = "0.2.0"


@dataclass
class CertificateRecord:
    """Immutable provenance record for a verified (or rejected) certificate."""

    schema_version: str = CERTIFICATE_SCHEMA_VERSION
    format: str = CertificateFormat.UNKNOWN.value
    certificate_hash: str = ""
    instance_hash: str = ""
    valid: bool = False
    checker_id: str = ""
    checker_version: str = ""
    verification_message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    steps_checked: int = 0
    runtime_seconds: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @staticmethod
    def content_hash(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()
