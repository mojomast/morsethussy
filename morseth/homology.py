"""Persistent homology computation using pure Python.

Implements a matrix reduction algorithm for computing persistent homology
from a filtered simplicial complex. Uses Smith normal form concepts for
boundary matrix reduction.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Optional

from morseth.models import Barcode, PersistenceDiagram, Simplex
from morseth.simplicial import SimplicialComplex, get_filtered_complex


def compute_persistent_homology(
    complex_: SimplicialComplex,
    max_dimension: int = 2,
) -> PersistenceDiagram:
    """Compute persistent homology from a filtered simplicial complex.

    Uses the standard reduction algorithm on the boundary matrix.

    Args:
        complex_: A filtered simplicial complex.
        max_dimension: Maximum homology dimension to compute.

    Returns:
        A PersistenceDiagram containing barcodes for each dimension.
    """
    barcodes: list[Barcode] = []

    # Get all simplices sorted by filtration value
    all_simplices = complex_.get_all_simplices_sorted()

    if not all_simplices:
        return PersistenceDiagram(barcodes)

    # Assign indices to simplices
    simplex_to_idx: dict[frozenset[str], int] = {}
    idx_to_simplex: dict[int, Simplex] = {}

    for i, s in enumerate(all_simplices):
        simplex_to_idx[s.vertices] = i
        idx_to_simplex[i] = s

    n = len(all_simplices)

    # Build boundary matrix
    # boundary[i][j] = 1 if simplex i is a face of simplex j
    boundary = _build_boundary_matrix(all_simplices, simplex_to_idx)

    # Reduce the boundary matrix
    # low[j] = row index of lowest 1 in column j (or -1 if column is zero)
    low = [-1] * n
    for j in range(n):
        if all_simplices[j].dimension == 0:
            # 0-simplices have no boundary
            low[j] = -1
            continue

        # Find the lowest nonzero entry in column j
        low[j] = _find_low(boundary, j)

        # Reduce: while another column has the same low, add that column
        while low[j] != -1:
            # Find a previous column with the same low
            found = False
            for k in range(j):
                if low[k] == low[j]:
                    # Add column k to column j (XOR)
                    _add_columns(boundary, k, j, n)
                    low[j] = _find_low(boundary, j)
                    found = True
                    break
            if not found:
                break

    # Extract barcodes from the reduced matrix
    # A column j with low[j] = i gives a barcode: birth at filtration[i], death at filtration[j]
    # A column that is entirely zero with no match gives an infinite bar
    paired: set[int] = set()

    for j in range(n):
        if low[j] != -1:
            i = low[j]
            paired.add(i)
            paired.add(j)

            dim_i = idx_to_simplex[i].dimension
            birth = idx_to_simplex[i].filtration_value
            death = idx_to_simplex[j].filtration_value

            # Only record if death > birth (positive persistence)
            if death > birth and dim_i <= max_dimension:
                barcodes.append(Barcode(
                    dimension=dim_i,
                    birth=birth,
                    death=death,
                ))

    # Unpaired columns that are zero correspond to infinite bars
    for j in range(n):
        if low[j] == -1 and j not in paired:
            dim_j = idx_to_simplex[j].dimension
            if dim_j <= max_dimension:
                birth = idx_to_simplex[j].filtration_value
                barcodes.append(Barcode(
                    dimension=dim_j,
                    birth=birth,
                    death=float("inf"),
                ))

    return PersistenceDiagram(barcodes=barcodes)


def _build_boundary_matrix(
    simplices: list[Simplex],
    simplex_to_idx: dict[frozenset[str], int],
) -> list[list[int]]:
    """Build the boundary matrix B where B[i][j] = 1 if simplex i is a face of simplex j.

    Uses sparse representation for efficiency.
    """
    n = len(simplices)
    # Use sets for sparse column storage
    boundary: list[set[int]] = [set() for _ in range(n)]

    for j, simplex in enumerate(simplices):
        if simplex.dimension == 0:
            continue

        # Boundary: all (dim-1)-dimensional faces
        vertices = sorted(simplex.vertices)
        for face_vertices in _faces(vertices):
            face_key = frozenset(face_vertices)
            if face_key in simplex_to_idx:
                i = simplex_to_idx[face_key]
                boundary[j].add(i)

    return boundary


def _faces(vertices: list[str]) -> list[list[str]]:
    """Compute all (n-1)-dimensional faces of an n-simplex.

    Each face is the simplex with one vertex removed.
    """
    result = []
    for i in range(len(vertices)):
        face = vertices[:i] + vertices[i + 1:]
        result.append(face)
    return result


def _find_low(boundary: list[set[int]], col: int) -> int:
    """Find the row index of the lowest nonzero entry in a column."""
    if not boundary[col]:
        return -1
    return max(boundary[col])


def _add_columns(boundary: list[set[int]], src: int, dst: int, n: int) -> None:
    """Add column src to column dst (XOR / symmetric difference)."""
    boundary[dst] = boundary[dst].symmetric_difference(boundary[src])


def compute_betti_numbers(
    persistence_diagram: PersistenceDiagram,
    threshold: float | None = None,
) -> dict[int, int]:
    """Compute Betti numbers from a persistence diagram at a given threshold.

    Betti number β_k counts the number of k-dimensional holes at the threshold.

    Args:
        persistence_diagram: The persistence diagram.
        threshold: Filtration threshold. If None, counts infinite bars only.

    Returns:
        Dictionary mapping dimension to Betti number.
    """
    return persistence_diagram.betti_numbers(threshold)


def compute_betti_numbers_at_thresholds(
    persistence_diagram: PersistenceDiagram,
    thresholds: list[float],
) -> list[dict[int, int]]:
    """Compute Betti numbers across a range of filtration thresholds.

    Args:
        persistence_diagram: The persistence diagram.
        thresholds: List of filtration thresholds.

    Returns:
        List of Betti number dictionaries, one per threshold.
    """
    return [compute_betti_numbers(persistence_diagram, t) for t in thresholds]
