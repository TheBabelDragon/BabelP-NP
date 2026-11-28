"""Base reduction types and composition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Generic, List, Optional, TypeVar

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")


@dataclass
class ReductionResult(Generic[B]):
    instance: B
    resource_account: Dict[str, Any] = field(default_factory=dict)
    provenance: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Reduction(Generic[A, B]):
    """Typed many-one reduction from problem A to problem B."""

    source_id: str
    dest_id: str
    name: str
    version: str
    transform: Callable[[A], ReductionResult[B]]
    # Optional: map a witness for B back to a witness for A
    witness_map: Optional[Callable[[A, B, Any], Any]] = None
    description: str = ""
    poly_time_claim: str = ""  # formal claim; not inferred from runtime

    def apply(self, instance: A) -> ReductionResult[B]:
        result = self.transform(instance)
        result.provenance = {
            "reduction": self.name,
            "version": self.version,
            "source": self.source_id,
            "dest": self.dest_id,
            **result.provenance,
        }
        return result


def compose(r1: Reduction[A, B], r2: Reduction[B, C]) -> Reduction[A, C]:
    """Compose two reductions: A → B → C."""

    def transform(inst: A) -> ReductionResult[C]:
        mid = r1.apply(inst)
        final = r2.apply(mid.instance)
        account = {
            "stage1": mid.resource_account,
            "stage2": final.resource_account,
        }
        return ReductionResult(
            instance=final.instance,
            resource_account=account,
            provenance={
                "composed": [r1.name, r2.name],
                **final.provenance,
            },
        )

    return Reduction(
        source_id=r1.source_id,
        dest_id=r2.dest_id,
        name=f"{r1.name}∘{r2.name}",
        version="0.1.0",
        transform=transform,
        description=f"Composition of {r1.name} and {r2.name}",
        poly_time_claim=f"Composition of polynomial reductions remains polynomial",
    )
