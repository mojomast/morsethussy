"""Filtration computation for simplicial complexes.

Computes the filtration of a simplicial complex by coupling strength,
producing a sequence of sub-complexes and their Betti numbers.
"""

from __future__ import annotations

import math

from morseth.models import (
    AnalysisResult,
    FiltrationResult,
    FiltrationStep,
    PersistenceDiagram,
    Simplex,
)
from morseth.simplicial import SimplicialComplex, build_complex, get_filtered_complex
from morseth.homology import compute_persistent_homology, compute_betti_numbers


def compute_filtration(
    complex_: SimplicialComplex,
    num_steps: int = 20,
    max_dimension: int = 2,
) -> FiltrationResult:
    """Compute a filtration analysis on a simplicial complex.

    Steps through filtration thresholds from 0.0 to 1.0, computing
    Betti numbers at each step.

    Args:
        complex_: The simplicial complex to analyze.
        num_steps: Number of filtration steps.
        max_dimension: Maximum homology dimension.

    Returns:
        FiltrationResult with steps and persistence diagram.
    """
    # First compute persistent homology on the full complex
    persistence_diagram = compute_persistent_homology(complex_, max_dimension)

    # Generate thresholds
    if num_steps <= 1:
        thresholds = [0.0]
    else:
        thresholds = [i / (num_steps - 1) for i in range(num_steps)]

    steps: list[FiltrationStep] = []
    for threshold in thresholds:
        betti = compute_betti_numbers(persistence_diagram, threshold)
        filtered = get_filtered_complex(complex_, threshold)

        step = FiltrationStep(
            threshold=threshold,
            betti_numbers=betti,
            simplices=filtered.get_all_simplices_sorted(),
        )
        steps.append(step)

    return FiltrationResult(
        steps=steps,
        persistence_diagram=persistence_diagram,
    )


def classify_features(
    filtration_result: FiltrationResult,
    persistent_threshold: float = 0.6,
    fragile_threshold: float = 0.2,
) -> dict[str, list[dict]]:
    """Classify topological features as persistent or fragile.

    A feature's persistence is computed as (death - birth) / filtration_range.
    Features surviving >60% of the range are "persistent" (robust).
    Features surviving <20% of the range are "fragile" (accidental).

    Args:
        filtration_result: The filtration analysis result.
        persistent_threshold: Fraction of range for persistent features.
        fragile_threshold: Fraction of range for fragile features.

    Returns:
        Dictionary with 'persistent' and 'fragile' feature lists.
    """
    diagram = filtration_result.persistence_diagram

    # Determine filtration range
    if not diagram.barcodes:
        return {"persistent": [], "fragile": []}

    finite_bars = [b for b in diagram.barcodes if b.is_finite]
    if not finite_bars:
        # All infinite bars — consider all persistent
        return {
            "persistent": [
                {
                    "dimension": b.dimension,
                    "birth": b.birth,
                    "death": "inf",
                    "persistence": float("inf"),
                    "type": "persistent",
                }
                for b in diagram.barcodes
            ],
            "fragile": [],
        }

    max_death = max(b.death for b in finite_bars)
    min_birth = min(b.birth for b in diagram.barcodes)
    filtration_range = max_death - min_birth if max_death > min_birth else 1.0

    persistent: list[dict] = []
    fragile: list[dict] = []

    for barcode in diagram.barcodes:
        if barcode.is_finite:
            relative_persistence = (barcode.death - barcode.birth) / filtration_range
        else:
            relative_persistence = float("inf")

        feature = {
            "dimension": barcode.dimension,
            "birth": barcode.birth,
            "death": barcode.death if barcode.is_finite else "inf",
            "persistence": relative_persistence,
        }

        if relative_persistence >= persistent_threshold:
            feature["type"] = "persistent"
            persistent.append(feature)
        elif relative_persistence <= fragile_threshold:
            feature["type"] = "fragile"
            fragile.append(feature)

    return {"persistent": persistent, "fragile": fragile}


def format_betti_table(filtration_result: FiltrationResult) -> str:
    """Format a Betti number dashboard for terminal display.

    Args:
        filtration_result: The filtration analysis result.

    Returns:
        Formatted string for terminal output.
    """
    lines: list[str] = []
    lines.append("Betti Numbers Across Filtration:")
    lines.append("")

    # Collect all dimensions present
    all_dims: set[int] = set()
    for step in filtration_result.steps:
        all_dims.update(step.betti_numbers.keys())

    beta_symbol = {0: "β₀", 1: "β₁", 2: "β₂", 3: "β₃"}
    dim_names = {0: "connected components", 1: "circular deps", 2: "voids (missing abstractions)"}

    for dim in sorted(all_dims):
        sym = beta_symbol.get(dim, f"β{dim}")
        values = [str(step.betti_numbers.get(dim, 0)) for step in filtration_result.steps]
        label = dim_names.get(dim, f"dim-{dim} features")
        lines.append(f"  {sym}:  {' → '.join(values)}  ({label})")

    # Classify features
    features = classify_features(filtration_result)

    if features["persistent"]:
        lines.append("")
        lines.append("Persistent Features (survive >60% of filtration range):")
        for f in features["persistent"]:
            dim_label = {0: "H₀", 1: "H₁", 2: "H₂"}.get(f["dimension"], f"H{f['dimension']}")
            death_str = f"{f['death']:.2f}" if isinstance(f["death"], float) else "inf"
            lines.append(
                f"  {dim_label}: birth={f['birth']:.2f} death={death_str}  persistence={f['persistence']:.2f}"
            )

    if features["fragile"]:
        lines.append("")
        lines.append("Fragile Features (survive <20% of filtration range):")
        for f in features["fragile"]:
            dim_label = {0: "H₀", 1: "H₁", 2: "H₂"}.get(f["dimension"], f"H{f['dimension']}")
            death_str = f"{f['death']:.2f}" if isinstance(f["death"], float) else "inf"
            lines.append(
                f"  {dim_label}: birth={f['birth']:.2f} death={death_str}  persistence={f['persistence']:.2f}"
            )

    return "\n".join(lines)
