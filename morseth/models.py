"""Data models for Morseth."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Function:
    """A function or method extracted from source code."""

    name: str
    file_path: str
    line_number: int
    module: str = ""
    is_method: bool = False
    class_name: str = ""

    @property
    def qualified_name(self) -> str:
        parts = []
        if self.module:
            parts.append(self.module)
        if self.class_name:
            parts.append(self.class_name)
        parts.append(self.name)
        return ".".join(parts)


@dataclass
class CallEdge:
    """A call relationship between two functions."""

    caller: Function
    callee: Function
    coupling_strength: float = 1.0  # 0.0 (weak) to 1.0 (strong)


@dataclass
class Simplex:
    """A simplex in a simplicial complex."""

    vertices: frozenset[str] = field(default_factory=frozenset)
    dimension: int = 0
    filtration_value: float = 0.0

    def __hash__(self) -> int:
        return hash((self.vertices, self.dimension))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Simplex):
            return NotImplemented
        return self.vertices == other.vertices and self.dimension == other.dimension


@dataclass
class Barcode:
    """A persistence barcode (birth, death) pair for a homology group."""

    dimension: int
    birth: float
    death: float  # float('inf') for infinite bars

    @property
    def persistence(self) -> float:
        if self.death == float("inf"):
            return float("inf")
        return self.death - self.birth

    @property
    def is_finite(self) -> bool:
        return self.death != float("inf")


@dataclass
class PersistenceDiagram:
    """A collection of barcodes for all homology dimensions."""

    barcodes: list[Barcode] = field(default_factory=list)

    def bars(self, dimension: int | None = None) -> list[Barcode]:
        if dimension is None:
            return list(self.barcodes)
        return [b for b in self.barcodes if b.dimension == dimension]

    def betti_numbers(self, threshold: float | None = None) -> dict[int, int]:
        """Compute Betti numbers at a given filtration threshold."""
        result: dict[int, int] = {}
        for barcode in self.barcodes:
            if threshold is not None:
                if barcode.birth <= threshold and (barcode.death > threshold or not barcode.is_finite):
                    result[barcode.dimension] = result.get(barcode.dimension, 0) + 1
            else:
                if not barcode.is_finite:
                    result[barcode.dimension] = result.get(barcode.dimension, 0) + 1
        return result


@dataclass
class FiltrationStep:
    """A single step in a filtration sequence."""

    threshold: float
    betti_numbers: dict[int, int] = field(default_factory=dict)
    simplices: list[Simplex] = field(default_factory=list)


@dataclass
class FiltrationResult:
    """The complete result of a filtration analysis."""

    steps: list[FiltrationStep] = field(default_factory=list)
    persistence_diagram: PersistenceDiagram = field(default_factory=PersistenceDiagram)

    def betti_curve(self, dimension: int) -> list[tuple[float, int]]:
        """Get Betti number curve for a given dimension across filtration."""
        return [(s.threshold, s.betti_numbers.get(dimension, 0)) for s in self.steps]


@dataclass
class CriticalPoint:
    """A threshold where topology changes significantly."""

    threshold: float
    dimension: int
    change_type: str  # "birth" or "death"
    description: str = ""


@dataclass
class DriftEntry:
    """A single data point in a topological drift series."""

    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    betti_numbers: dict[int, int] = field(default_factory=dict)
    commit_hash: str = ""


@dataclass
class DriftResult:
    """The result of a topological drift analysis."""

    entries: list[DriftEntry] = field(default_factory=list)
    total_drift: float = 0.0
    drift_metric: str = "bottleneck"


@dataclass
class AnalysisResult:
    """Complete analysis result for a codebase."""

    functions: list[Function] = field(default_factory=list)
    call_edges: list[CallEdge] = field(default_factory=list)
    filtration_result: FiltrationResult = field(default_factory=FiltrationResult)
    critical_points: list[CriticalPoint] = field(default_factory=list)
    source_path: str = ""
    analyzed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    language: str = "python"
