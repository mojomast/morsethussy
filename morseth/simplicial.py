"""Simplicial complex construction from code structure.

Builds a filtered simplicial complex from the call graph and module structure:
- Vertices (0-simplices) = functions/methods
- Edges (1-simplices) = call relationships
- Faces (2-simplices) = triples of functions in the same file
- Tetrahedra (3-simplices) = sets of 4+ functions in the same module
"""

from __future__ import annotations

from itertools import combinations
from collections import defaultdict
from typing import Optional

from morseth.models import CallEdge, Function, Simplex


class SimplicialComplex:
    """A filtered simplicial complex built from code structure."""

    def __init__(self) -> None:
        self.simplices: dict[int, list[Simplex]] = defaultdict(list)
        self._vertex_set: set[str] = set()

    def add_simplex(self, simplex: Simplex) -> None:
        """Add a simplex to the complex."""
        self.simplices[simplex.dimension].append(simplex)
        self._vertex_set.update(simplex.vertices)

    @property
    def vertices(self) -> set[str]:
        return self._vertex_set

    @property
    def dimension(self) -> int:
        """Maximum dimension of any simplex in the complex."""
        if not self.simplices:
            return -1
        return max(self.simplices.keys())

    def get_simplices(self, dimension: int) -> list[Simplex]:
        """Get all simplices of a given dimension."""
        return self.simplices.get(dimension, [])

    def num_simplices(self, dimension: int | None = None) -> int:
        """Count simplices, optionally filtered by dimension."""
        if dimension is not None:
            return len(self.simplices.get(dimension, []))
        return sum(len(v) for v in self.simplices.values())

    def get_all_simplices_sorted(self) -> list[Simplex]:
        """Get all simplices sorted by (filtration_value, dimension)."""
        all_s: list[Simplex] = []
        for simp_list in self.simplices.values():
            all_s.extend(simp_list)
        return sorted(all_s, key=lambda s: (s.filtration_value, s.dimension))


def build_complex(
    functions: list[Function],
    call_edges: list[CallEdge],
    max_dimension: int = 3,
) -> SimplicialComplex:
    """Build a simplicial complex from functions and call edges.

    Args:
        functions: List of extracted functions.
        call_edges: List of call relationships.
        max_dimension: Maximum simplex dimension to generate.

    Returns:
        A SimplicialComplex with filtration values based on coupling strength.
    """
    complex_ = SimplicialComplex()

    if not functions:
        return complex_

    # Map qualified names for quick lookup
    vertex_names: dict[str, Function] = {}
    for func in functions:
        qname = func.qualified_name
        vertex_names[qname] = func
        # Add 0-simplices (vertices)
        complex_.add_simplex(Simplex(
            vertices=frozenset({qname}),
            dimension=0,
            filtration_value=0.0,
        ))

    # Add 1-simplices (edges) from call relationships
    for edge in call_edges:
        caller_name = edge.caller.qualified_name
        callee_name = edge.callee.qualified_name
        if caller_name != callee_name:
            # Filtration value = 1 - coupling_strength (higher coupling = lower filtration = appears earlier)
            filtration = 1.0 - edge.coupling_strength
            complex_.add_simplex(Simplex(
                vertices=frozenset({caller_name, callee_name}),
                dimension=1,
                filtration_value=filtration,
            ))

    # Build higher-dimensional simplices from file/module groupings
    _add_file_simplices(complex_, functions, max_dimension)

    return complex_


def _add_file_simplices(
    complex_: SimplicialComplex,
    functions: list[Function],
    max_dimension: int,
) -> None:
    """Add higher-dimensional simplices based on file/module co-location.

    Functions in the same file form cliques. Triples of functions in the
    same file form 2-simplices, quadruples form 3-simplices, etc.
    """
    # Group functions by file
    file_functions: dict[str, list[str]] = defaultdict(list)
    for func in functions:
        file_functions[func.file_path].append(func.qualified_name)

    # For each file with enough functions, add higher simplices
    for file_path, func_names in file_functions.items():
        n = len(func_names)
        if n < 3:
            continue

        # Add 2-simplices (triangles) for triples in same file
        if max_dimension >= 2:
            for triple in combinations(func_names, 3):
                # Check if all edges exist; if not, add them with weaker coupling
                vertices = frozenset(triple)
                # Filtration value for file-based simplices is moderate
                complex_.add_simplex(Simplex(
                    vertices=vertices,
                    dimension=2,
                    filtration_value=0.5,
                ))

        # Add 3-simplices (tetrahedra) for quadruples in same file
        if max_dimension >= 3 and n >= 4:
            for quad in combinations(func_names, 4):
                vertices = frozenset(quad)
                complex_.add_simplex(Simplex(
                    vertices=vertices,
                    dimension=3,
                    filtration_value=0.6,
                ))


def get_filtered_complex(
    complex_: SimplicialComplex,
    threshold: float,
) -> SimplicialComplex:
    """Return a sub-complex containing only simplices with filtration <= threshold.

    This corresponds to the complex at a given coupling strength threshold.
    """
    filtered = SimplicialComplex()
    for dim, simplices in complex_.simplices.items():
        for s in simplices:
            if s.filtration_value <= threshold:
                filtered.add_simplex(s)
    return filtered
