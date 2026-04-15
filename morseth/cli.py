"""Command-line interface for Morseth.

Provides commands for analyzing code structure using topological invariants:
  analyze  — Compute Betti numbers and persistent homology
  diff     — Compare two codebases topologically
  drift    — Track topological drift over git history
  diagram  — Generate persistence diagram as SVG
  critical — Find critical thresholds where topology changes
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from morseth import __version__
from morseth.models import AnalysisResult
from morseth.ast_parser import parse_directory
from morseth.simplicial import build_complex
from morseth.homology import compute_persistent_homology, compute_betti_numbers
from morseth.filtration import compute_filtration, format_betti_table
from morseth.distance import bottleneck_distance, wasserstein_distance
from morseth.critical import (
    find_critical_points,
    find_major_transitions,
    compute_critical_threshold,
    format_critical_report,
)
from morseth.diagram import generate_svg, generate_barcode_svg
from morseth.drift import compute_drift, format_drift_report


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the Morseth CLI."""
    parser = argparse.ArgumentParser(
        prog="morseth",
        description="Morseth — Topological Invariants of Code Structure",
    )
    parser.add_argument(
        "--version", action="version", version=f"morseth {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # analyze command
    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze a codebase's topological structure"
    )
    analyze_parser.add_argument(
        "source", type=str, help="Path to source directory"
    )
    analyze_parser.add_argument(
        "--lang", type=str, default="python", help="Programming language (default: python)"
    )
    analyze_parser.add_argument(
        "--filtration-steps", type=int, default=20,
        help="Number of filtration steps (default: 20)"
    )
    analyze_parser.add_argument(
        "--max-dimension", type=int, default=2,
        help="Maximum homology dimension to compute (default: 2)"
    )

    # diff command
    diff_parser = subparsers.add_parser(
        "diff", help="Compare two codebases topologically"
    )
    diff_parser.add_argument(
        "source1", type=str, help="Path to first source directory"
    )
    diff_parser.add_argument(
        "source2", type=str, help="Path to second source directory"
    )
    diff_parser.add_argument(
        "--bottleneck-distance", action="store_true", default=False,
        help="Compute bottleneck distance"
    )
    diff_parser.add_argument(
        "--wasserstein-distance", action="store_true", default=False,
        help="Compute Wasserstein distance"
    )
    diff_parser.add_argument(
        "--max-dimension", type=int, default=2,
        help="Maximum homology dimension (default: 2)"
    )

    # drift command
    drift_parser = subparsers.add_parser(
        "drift", help="Track topological drift over git history"
    )
    drift_parser.add_argument(
        "source", type=str, help="Path to source directory"
    )
    drift_parser.add_argument(
        "--since", type=str, default="6m",
        help="Git history range (default: 6m)"
    )
    drift_parser.add_argument(
        "--metric", type=str, default="bottleneck",
        choices=["bottleneck", "wasserstein"],
        help="Distance metric for drift (default: bottleneck)"
    )
    drift_parser.add_argument(
        "--max-commits", type=int, default=50,
        help="Maximum commits to analyze (default: 50)"
    )

    # diagram command
    diagram_parser = subparsers.add_parser(
        "diagram", help="Generate persistence diagram as SVG"
    )
    diagram_parser.add_argument(
        "source", type=str, help="Path to source directory"
    )
    diagram_parser.add_argument(
        "--output", "-o", type=str, default="persistence.svg",
        help="Output SVG file path (default: persistence.svg)"
    )
    diagram_parser.add_argument(
        "--type", choices=["diagram", "barcode"], default="diagram",
        help="Diagram type (default: diagram)"
    )
    diagram_parser.add_argument(
        "--max-dimension", type=int, default=2,
        help="Maximum homology dimension (default: 2)"
    )

    # critical command
    critical_parser = subparsers.add_parser(
        "critical", help="Find critical thresholds where topology changes most"
    )
    critical_parser.add_argument(
        "source", type=str, help="Path to source directory"
    )
    critical_parser.add_argument(
        "--filtration-steps", type=int, default=20,
        help="Number of filtration steps (default: 20)"
    )
    critical_parser.add_argument(
        "--max-dimension", type=int, default=2,
        help="Maximum homology dimension (default: 2)"
    )

    return parser


def cmd_analyze(args: argparse.Namespace) -> int:
    """Execute the 'analyze' command."""
    source = Path(getattr(args, "source", "."))
    lang = getattr(args, "lang", "python")
    filtration_steps = getattr(args, "filtration_steps", 20)
    max_dimension = getattr(args, "max_dimension", 2)

    if not source.exists():
        print(f"Error: Source path does not exist: {source}", file=sys.stderr)
        return 1

    print(f"Analyzing {source} (language: {lang})...")
    functions, edges = parse_directory(source, language=lang)
    print(f"  Found {len(functions)} functions, {len(edges)} call edges")

    complex_ = build_complex(functions, edges, max_dimension=max_dimension)
    print(f"  Built simplicial complex: {complex_.num_simplices()} simplices")

    filtration_result = compute_filtration(complex_, num_steps=filtration_steps, max_dimension=max_dimension)

    print()
    print(format_betti_table(filtration_result))

    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    """Execute the 'diff' command."""
    source1 = Path(getattr(args, "source1", "."))
    source2 = Path(getattr(args, "source2", "."))
    max_dimension = getattr(args, "max_dimension", 2)

    if not source1.exists():
        print(f"Error: Source path does not exist: {source1}", file=sys.stderr)
        return 1
    if not source2.exists():
        print(f"Error: Source path does not exist: {source2}", file=sys.stderr)
        return 1

    # Analyze first codebase
    functions1, edges1 = parse_directory(source1)
    complex1 = build_complex(functions1, edges1, max_dimension=max_dimension)
    diagram1 = compute_persistent_homology(complex1, max_dimension=max_dimension)

    # Analyze second codebase
    functions2, edges2 = parse_directory(source2)
    complex2 = build_complex(functions2, edges2, max_dimension=max_dimension)
    diagram2 = compute_persistent_homology(complex2, max_dimension=max_dimension)

    print(f"Codebase 1: {len(functions1)} functions, {len(edges1)} edges")
    print(f"Codebase 2: {len(functions2)} functions, {len(edges2)} edges")
    print()

    # Compute distances
    if getattr(args, "bottleneck_distance", False) or not getattr(args, "wasserstein_distance", False):
        bd = bottleneck_distance(diagram1, diagram2)
        print(f"Bottleneck Distance: {bd:.4f}")

    if getattr(args, "wasserstein_distance", False):
        wd = wasserstein_distance(diagram1, diagram2)
        print(f"Wasserstein-1 Distance: {wd:.4f}")

    # Show Betti number comparison
    betti1 = compute_betti_numbers(diagram1, threshold=0.5)
    betti2 = compute_betti_numbers(diagram2, threshold=0.5)

    print()
    print("Betti Numbers at threshold 0.5:")
    all_dims = sorted(set(betti1.keys()) | set(betti2.keys()))
    for dim in all_dims:
        v1 = betti1.get(dim, 0)
        v2 = betti2.get(dim, 0)
        delta = v2 - v1
        sign = "+" if delta > 0 else ""
        print(f"  β{dim}: {v1} → {v2} ({sign}{delta})")

    return 0


def cmd_drift(args: argparse.Namespace) -> int:
    """Execute the 'drift' command."""
    source = Path(getattr(args, "source", "."))
    since = getattr(args, "since", "6m")
    metric = getattr(args, "metric", "bottleneck")
    max_commits = getattr(args, "max_commits", 50)

    if not source.exists():
        print(f"Error: Source path does not exist: {source}", file=sys.stderr)
        return 1

    print(f"Computing topological drift over git history (since: {since})...")
    drift_result = compute_drift(source, since=since, metric=metric, max_commits=max_commits)
    print(format_drift_report(drift_result))

    return 0


def cmd_diagram(args: argparse.Namespace) -> int:
    """Execute the 'diagram' command."""
    source = Path(getattr(args, "source", "."))
    output = getattr(args, "output", "persistence.svg")
    diagram_type = getattr(args, "type", "diagram")
    max_dimension = getattr(args, "max_dimension", 2)

    if not source.exists():
        print(f"Error: Source path does not exist: {source}", file=sys.stderr)
        return 1

    functions, edges = parse_directory(source)
    complex_ = build_complex(functions, edges, max_dimension=max_dimension)
    diagram = compute_persistent_homology(complex_, max_dimension=max_dimension)

    if diagram_type == "barcode":
        svg = generate_barcode_svg(diagram, title=f"Barcode Diagram: {source}")
    else:
        svg = generate_svg(diagram, title=f"Persistence Diagram: {source}")

    output_path = Path(output)
    output_path.write_text(svg, encoding="utf-8")
    print(f"Diagram saved to {output_path}")

    return 0


def cmd_critical(args: argparse.Namespace) -> int:
    """Execute the 'critical' command."""
    source = Path(getattr(args, "source", "."))
    filtration_steps = getattr(args, "filtration_steps", 20)
    max_dimension = getattr(args, "max_dimension", 2)

    if not source.exists():
        print(f"Error: Source path does not exist: {source}", file=sys.stderr)
        return 1

    functions, edges = parse_directory(source)
    complex_ = build_complex(functions, edges, max_dimension=max_dimension)
    filtration_result = compute_filtration(complex_, num_steps=filtration_steps, max_dimension=max_dimension)

    critical_points = find_critical_points(filtration_result)
    major_threshold = compute_critical_threshold(filtration_result)

    print(format_critical_report(critical_points, major_threshold))

    return 0


COMMAND_MAP = {
    "analyze": cmd_analyze,
    "diff": cmd_diff,
    "drift": cmd_drift,
    "diagram": cmd_diagram,
    "critical": cmd_critical,
}


def main(argv: list[str] | None = None) -> int:
    """Main entry point for the Morseth CLI."""
    parser = create_parser()
    args = parser.parse_args(argv)

    command = getattr(args, "command", None)
    if command is None:
        parser.print_help()
        return 0

    handler = COMMAND_MAP.get(command)
    if handler is None:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
