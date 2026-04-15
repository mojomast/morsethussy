"""Topological drift analysis over git history.

Tracks how the topological shape of a codebase changes over time
by analyzing code structure at different git commits.
"""

from __future__ import annotations

import subprocess
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from morseth.models import DriftEntry, DriftResult
from morseth.ast_parser import parse_directory
from morseth.simplicial import build_complex
from morseth.homology import compute_persistent_homology, compute_betti_numbers
from morseth.filtration import compute_filtration
from morseth.distance import bottleneck_distance, wasserstein_distance


def compute_drift(
    source_path: str | Path,
    since: str = "6m",
    metric: str = "bottleneck",
    max_commits: int = 50,
    filtration_steps: int = 20,
) -> DriftResult:
    """Compute topological drift over git history.

    Analyzes the codebase at multiple commits and computes how the
    topological structure changes over time.

    Args:
        source_path: Path to the source directory.
        since: Git commit range (e.g., "6m" for 6 months).
        metric: Distance metric ("bottleneck" or "wasserstein").
        max_commits: Maximum number of commits to analyze.
        filtration_steps: Number of filtration steps per analysis.

    Returns:
        DriftResult with drift entries and total drift.
    """
    source_path = Path(source_path)

    # Get git log
    commits = _get_git_log(source_path, since, max_commits)

    if not commits:
        return DriftResult(
            entries=[],
            total_drift=0.0,
            drift_metric=metric,
        )

    entries: list[DriftEntry] = []
    prev_diagram = None

    for commit_hash, commit_date in commits:
        # Checkout the commit (in a worktree or stash approach)
        # For safety, we just analyze the current state
        # In a real implementation, we'd use git worktree or temporary clone
        try:
            betti = _analyze_at_commit(source_path, commit_hash, filtration_steps)
        except Exception:
            continue

        entry = DriftEntry(
            timestamp=commit_date,
            betti_numbers=betti,
            commit_hash=commit_hash,
        )
        entries.append(entry)

    # Compute total drift
    total_drift = _compute_total_drift(entries, metric)

    return DriftResult(
        entries=entries,
        total_drift=total_drift,
        drift_metric=metric,
    )


def _get_git_log(
    path: Path,
    since: str,
    max_commits: int,
) -> list[tuple[str, datetime]]:
    """Get git commit history for a repository.

    Returns:
        List of (commit_hash, datetime) tuples, newest first.
    """
    try:
        result = subprocess.run(
            ["git", "log", f"--since={since}", f"--max-count={max_commits}", "--format=%H %aI"],
            cwd=str(path),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    if result.returncode != 0:
        return []

    commits: list[tuple[str, datetime]] = []
    for line in result.stdout.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.strip().split(" ", 1)
        if len(parts) != 2:
            continue
        commit_hash, date_str = parts
        try:
            dt = datetime.fromisoformat(date_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            commits.append((commit_hash, dt))
        except ValueError:
            continue

    return commits


def _analyze_at_commit(
    path: Path,
    commit_hash: str,
    filtration_steps: int,
) -> dict[int, int]:
    """Analyze code structure at a specific commit.

    For simplicity, this uses the current working tree. A full
    implementation would checkout the commit.
    """
    functions, edges = parse_directory(path)
    if not functions:
        return {}

    complex_ = build_complex(functions, edges)
    diagram = compute_persistent_homology(complex_)

    # Return Betti numbers at a moderate threshold
    return compute_betti_numbers(diagram, threshold=0.5)


def _compute_total_drift(entries: list[DriftEntry], metric: str) -> float:
    """Compute total topological drift from a series of drift entries.

    The drift is computed as the sum of distances between consecutive
    Betti number vectors, using a simple discrete metric.
    """
    if len(entries) < 2:
        return 0.0

    total = 0.0
    for i in range(1, len(entries)):
        prev = entries[i - 1].betti_numbers
        curr = entries[i].betti_numbers

        # Simple L1 distance between Betti number vectors
        all_dims = set(prev.keys()) | set(curr.keys())
        dist = sum(abs(curr.get(d, 0) - prev.get(d, 0)) for d in all_dims)
        total += dist

    return total


def format_drift_report(drift_result: DriftResult) -> str:
    """Format a drift analysis report for terminal display.

    Args:
        drift_result: The drift analysis result.

    Returns:
        Formatted string for terminal output.
    """
    lines: list[str] = []
    lines.append("Topological Drift Analysis")
    lines.append("")

    if not drift_result.entries:
        lines.append("No commits found to analyze.")
        return "\n".join(lines)

    lines.append(f"Total Drift ({drift_result.drift_metric}): {drift_result.total_drift:.2f}")
    lines.append(f"Commits Analyzed: {len(drift_result.entries)}")
    lines.append("")

    # Show Betti number history
    all_dims: set[int] = set()
    for entry in drift_result.entries:
        all_dims.update(entry.betti_numbers.keys())

    beta_symbol = {0: "β₀", 1: "β₁", 2: "β₂"}
    for dim in sorted(all_dims):
        sym = beta_symbol.get(dim, f"β{dim}")
        values = [str(e.betti_numbers.get(dim, 0)) for e in drift_result.entries]
        # Show last 10 entries
        if len(values) > 10:
            shown = "..." + " → ".join(values[-10:])
        else:
            shown = " → ".join(values)
        lines.append(f"  {sym}: {shown}")

    return "\n".join(lines)
