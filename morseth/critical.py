"""Critical point detection using Morse-theoretic analysis.

Identifies thresholds where topology changes most significantly —
analogous to phase transitions in physics. These are the coupling
strengths where the codebase's structural shape undergoes the
largest transformation.
"""

from __future__ import annotations

from morseth.models import (
    CriticalPoint,
    FiltrationResult,
    FiltrationStep,
    PersistenceDiagram,
)


def find_critical_points(
    filtration_result: FiltrationResult,
    min_change: int = 1,
) -> list[CriticalPoint]:
    """Find critical points in a filtration where topology changes.

    A critical point occurs when a Betti number changes between
    consecutive filtration steps. The magnitude of change determines
    the significance.

    Args:
        filtration_result: The filtration analysis result.
        min_change: Minimum absolute change to report.

    Returns:
        List of CriticalPoint objects.
    """
    critical_points: list[CriticalPoint] = []
    steps = filtration_result.steps

    if len(steps) < 2:
        return critical_points

    for i in range(1, len(steps)):
        prev = steps[i - 1]
        curr = steps[i]

        # Check all dimensions for changes
        all_dims = set(prev.betti_numbers.keys()) | set(curr.betti_numbers.keys())

        for dim in sorted(all_dims):
            prev_val = prev.betti_numbers.get(dim, 0)
            curr_val = curr.betti_numbers.get(dim, 0)
            change = curr_val - prev_val

            if abs(change) < min_change:
                continue

            change_type = "birth" if change > 0 else "death"
            description = _describe_change(dim, change, curr.threshold)

            critical_points.append(CriticalPoint(
                threshold=curr.threshold,
                dimension=dim,
                change_type=change_type,
                description=description,
            ))

    return critical_points


def _describe_change(dimension: int, change: int, threshold: float) -> str:
    """Generate a human-readable description of a topological change."""
    dim_names = {
        0: "connected component",
        1: "circular dependency",
        2: "void (missing abstraction)",
    }
    name = dim_names.get(dimension, f"dim-{dimension} feature")

    if change > 0:
        if change == 1:
            return f"New {name} appears at threshold {threshold:.2f}"
        else:
            return f"{change} new {name}s appear at threshold {threshold:.2f}"
    else:
        abs_change = abs(change)
        if abs_change == 1:
            return f"{name.capitalize()} disappears at threshold {threshold:.2f}"
        else:
            return f"{abs_change} {name}s disappear at threshold {threshold:.2f}"


def find_major_transitions(
    filtration_result: FiltrationResult,
    top_k: int = 5,
) -> list[CriticalPoint]:
    """Find the most significant topological transitions.

    Ranks critical points by the magnitude of Betti number change.

    Args:
        filtration_result: The filtration analysis result.
        top_k: Number of top transitions to return.

    Returns:
        List of the most significant CriticalPoint objects.
    """
    critical_points = find_critical_points(filtration_result)

    steps = filtration_result.steps
    step_map = {s.threshold: s for s in steps}

    def significance(cp: CriticalPoint) -> int:
        # Find the Betti number change magnitude
        idx = None
        for i, s in enumerate(steps):
            if abs(s.threshold - cp.threshold) < 1e-9:
                idx = i
                break
        if idx is None or idx == 0:
            return 1
        prev = steps[idx - 1]
        curr = steps[idx]
        return abs(curr.betti_numbers.get(cp.dimension, 0) - prev.betti_numbers.get(cp.dimension, 0))

    ranked = sorted(critical_points, key=significance, reverse=True)
    return ranked[:top_k]


def compute_critical_threshold(
    filtration_result: FiltrationResult,
) -> float | None:
    """Find the single most critical threshold — where the most
    topological change occurs in a single step.

    This is the Morse-theoretic "critical point" of the codebase.

    Args:
        filtration_result: The filtration analysis result.

    Returns:
        The threshold value, or None if no significant change found.
    """
    critical_points = find_critical_points(filtration_result)

    if not critical_points:
        return None

    steps = filtration_result.steps

    # Find the step with the largest total Betti number change
    max_change = 0
    max_threshold = None

    for i in range(1, len(steps)):
        prev = steps[i - 1]
        curr = steps[i]

        all_dims = set(prev.betti_numbers.keys()) | set(curr.betti_numbers.keys())
        total_change = sum(
            abs(curr.betti_numbers.get(d, 0) - prev.betti_numbers.get(d, 0))
            for d in all_dims
        )

        if total_change > max_change:
            max_change = total_change
            max_threshold = curr.threshold

    return max_threshold


def format_critical_report(
    critical_points: list[CriticalPoint],
    major_threshold: float | None = None,
) -> str:
    """Format a critical point analysis report for terminal display.

    Args:
        critical_points: List of detected critical points.
        major_threshold: The single most critical threshold.

    Returns:
        Formatted string for terminal output.
    """
    lines: list[str] = []

    if major_threshold is not None:
        lines.append(f"Most Critical Threshold: {major_threshold:.2f}")
        lines.append("(This is where the codebase undergoes the largest topological change)")
        lines.append("")

    if critical_points:
        lines.append("Topological Phase Transitions:")
        lines.append("")
        for cp in critical_points:
            dim_label = {0: "H₀", 1: "H₁", 2: "H₂"}.get(cp.dimension, f"H{cp.dimension}")
            lines.append(f"  Threshold {cp.threshold:.2f} [{dim_label}] {cp.change_type}")
            lines.append(f"    {cp.description}")
    else:
        lines.append("No significant topological transitions detected.")

    return "\n".join(lines)
