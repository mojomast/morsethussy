"""Distance metrics for persistence diagrams.

Implements bottleneck and Wasserstein distances for comparing
persistence diagrams — used to quantify structural change between
codebase versions.
"""

from __future__ import annotations

import math
from typing import Optional

from morseth.models import Barcode, PersistenceDiagram


def bottleneck_distance(
    diag1: PersistenceDiagram,
    diag2: PersistenceDiagram,
    dimension: int | None = None,
) -> float:
    """Compute the bottleneck distance between two persistence diagrams.

    The bottleneck distance is the infimum over all perfect matchings
    of the maximum distance between matched points. Uses a simplified
    computation based on the Hausdorff-like approach.

    For finite diagrams, this uses a greedy approximation to the
    optimal matching.

    Args:
        diag1: First persistence diagram.
        diag2: Second persistence diagram.
        dimension: If specified, only compare barcodes of this dimension.

    Returns:
        The bottleneck distance (float).
    """
    bars1 = diag1.bars(dimension)
    bars2 = diag2.bars(dimension)

    if not bars1 and not bars2:
        return 0.0
    if not bars1 or not bars2:
        # One empty: distance is max cost of matching to diagonal
        non_empty = bars1 or bars2
        return max(_cost_to_diagonal(b) for b in non_empty)

    # Convert barcodes to (birth, death) points
    points1 = [(b.birth, b.death if b.is_finite else float("inf")) for b in bars1]
    points2 = [(b.birth, b.death if b.is_finite else float("inf")) for b in bars2]

    # Use a greedy approximation: sort both sets and match in order
    return _greedy_bottleneck(points1, points2)


def wasserstein_distance(
    diag1: PersistenceDiagram,
    diag2: PersistenceDiagram,
    p: int = 1,
    dimension: int | None = None,
) -> float:
    """Compute the p-Wasserstein distance between two persistence diagrams.

    The p-Wasserstein distance is the p-th root of the sum of p-th powers
    of distances in an optimal matching.

    Args:
        diag1: First persistence diagram.
        diag2: Second persistence diagram.
        p: Power parameter (1=Wasserstein-1, 2=Wasserstein-2).
        dimension: If specified, only compare barcodes of this dimension.

    Returns:
        The Wasserstein-p distance.
    """
    bars1 = diag1.bars(dimension)
    bars2 = diag2.bars(dimension)

    if not bars1 and not bars2:
        return 0.0

    points1 = [(b.birth, b.death if b.is_finite else float("inf")) for b in bars1]
    points2 = [(b.birth, b.death if b.is_finite else float("inf")) for b in bars2]

    return _greedy_wasserstein(points1, points2, p)


def _point_distance(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    """L-infinity distance between two persistence points."""
    return max(abs(p1[0] - p2[0]), abs(p1[1] - p2[1]))


def _cost_to_diagonal(bar: Barcode) -> float:
    """Cost of matching a barcode to the diagonal (birth=death line)."""
    if not bar.is_finite:
        return float("inf")
    return (bar.death - bar.birth) / 2.0


def _greedy_bottleneck(
    points1: list[tuple[float, float]],
    points2: list[tuple[float, float]],
) -> float:
    """Greedy approximation of bottleneck distance.

    Sorts both point sets by (birth+death)/2 and matches in order,
    with remaining points matched to the diagonal.
    """
    # Sort by midpoint
    p1_sorted = sorted(points1, key=lambda p: (p[0] + p[1]) / 2 if p[1] != float("inf") else float("inf"))
    p2_sorted = sorted(points2, key=lambda p: (p[0] + p[1]) / 2 if p[1] != float("inf") else float("inf"))

    max_dist = 0.0

    # Match common subset
    n = min(len(p1_sorted), len(p2_sorted))
    for i in range(n):
        dist = _point_distance(p1_sorted[i], p2_sorted[i])
        max_dist = max(max_dist, dist)

    # Remaining points matched to diagonal
    for i in range(n, len(p1_sorted)):
        birth, death = p1_sorted[i]
        if death != float("inf"):
            diag_cost = (death - birth) / 2.0
            max_dist = max(max_dist, diag_cost)

    for i in range(n, len(p2_sorted)):
        birth, death = p2_sorted[i]
        if death != float("inf"):
            diag_cost = (death - birth) / 2.0
            max_dist = max(max_dist, diag_cost)

    return max_dist


def _greedy_wasserstein(
    points1: list[tuple[float, float]],
    points2: list[tuple[float, float]],
    p: int,
) -> float:
    """Greedy approximation of Wasserstein-p distance."""
    p1_sorted = sorted(points1, key=lambda pt: (pt[0] + pt[1]) / 2 if pt[1] != float("inf") else float("inf"))
    p2_sorted = sorted(points2, key=lambda pt: (pt[0] + pt[1]) / 2 if pt[1] != float("inf") else float("inf"))

    total = 0.0

    n = min(len(p1_sorted), len(p2_sorted))
    for i in range(n):
        dist = _point_distance(p1_sorted[i], p2_sorted[i])
        total += dist ** p

    # Remaining points matched to diagonal
    for i in range(n, len(p1_sorted)):
        birth, death = p1_sorted[i]
        if death != float("inf"):
            diag_cost = (death - birth) / 2.0
            total += diag_cost ** p

    for i in range(n, len(p2_sorted)):
        birth, death = p2_sorted[i]
        if death != float("inf"):
            diag_cost = (death - birth) / 2.0
            total += diag_cost ** p

    return total ** (1.0 / p) if total > 0 else 0.0
