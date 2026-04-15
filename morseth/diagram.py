"""Persistence diagram SVG generation.

Generates SVG persistence diagrams showing birth vs death of
topological features across the filtration.
"""

from __future__ import annotations

import math
from morseth.models import PersistenceDiagram, Barcode


# SVG color palette for dimensions
DIM_COLORS = {
    0: "#2563eb",  # Blue
    1: "#dc2626",  # Red
    2: "#16a34a",  # Green
    3: "#9333ea",  # Purple
}

DIM_LABELS = {
    0: "H₀ (components)",
    1: "H₁ (cycles)",
    2: "H₂ (voids)",
    3: "H₃ (3-voids)",
}


def generate_svg(
    diagram: PersistenceDiagram,
    width: int = 600,
    height: int = 600,
    title: str = "Persistence Diagram",
    max_death: float | None = None,
) -> str:
    """Generate an SVG persistence diagram.

    Plots birth (x-axis) vs death (y-axis). Points above the diagonal
    represent topological features. The diagonal line represents
    features with zero persistence.

    Args:
        diagram: The persistence diagram to visualize.
        width: SVG width in pixels.
        height: SVG height in pixels.
        title: Title for the diagram.
        max_death: Maximum death value for axis scaling. If None, auto-computed.

    Returns:
        SVG string.
    """
    margin = 60
    plot_width = width - 2 * margin
    plot_height = height - 2 * margin

    # Determine axis range
    finite_bars = [b for b in diagram.barcodes if b.is_finite]

    if not finite_bars:
        # No finite features — just draw empty diagram
        return _empty_svg(width, height, title, "No finite topological features detected")

    if max_death is None:
        max_val = max(max(b.birth for b in finite_bars), max(b.death for b in finite_bars))
        max_val = max(max_val, 0.1)  # Ensure non-zero range
    else:
        max_val = max_death

    # Add padding
    max_val *= 1.1

    def scale_x(val: float) -> float:
        return margin + (val / max_val) * plot_width

    def scale_y(val: float) -> float:
        return height - margin - (val / max_val) * plot_height

    # Build SVG
    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">')

    # Background
    parts.append(f'<rect width="{width}" height="{height}" fill="#fafafa" />')

    # Title
    parts.append(f'<text x="{width // 2}" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#1f2937">{title}</text>')

    # Plot area
    parts.append(f'<rect x="{margin}" y="{margin}" width="{plot_width}" height="{plot_height}" fill="white" stroke="#d1d5db" />')

    # Diagonal line (birth = death)
    parts.append(
        f'<line x1="{scale_x(0)}" y1="{scale_y(0)}" '
        f'x2="{scale_x(max_val)}" y2="{scale_y(max_val)}" '
        f'stroke="#e5e7eb" stroke-width="1" stroke-dasharray="5,5" />'
    )

    # Axis labels
    parts.append(f'<text x="{width // 2}" y="{height - 10}" text-anchor="middle" font-size="12" fill="#6b7280">Birth</text>')
    parts.append(f'<text x="15" y="{height // 2}" text-anchor="middle" font-size="12" fill="#6b7280" transform="rotate(-90, 15, {height // 2})">Death</text>')

    # Tick marks
    num_ticks = 5
    for i in range(num_ticks + 1):
        val = (i / num_ticks) * max_val
        x = scale_x(val)
        y = scale_y(val)
        # X-axis tick
        parts.append(f'<line x1="{x}" y1="{height - margin}" x2="{x}" y2="{height - margin + 5}" stroke="#9ca3af" />')
        parts.append(f'<text x="{x}" y="{height - margin + 18}" text-anchor="middle" font-size="10" fill="#6b7280">{val:.1f}</text>')
        # Y-axis tick
        parts.append(f'<line x1="{margin - 5}" y1="{y}" x2="{margin}" y2="{y}" stroke="#9ca3af" />')
        parts.append(f'<text x="{margin - 10}" y="{y + 4}" text-anchor="end" font-size="10" fill="#6b7280">{val:.1f}</text>')

    # Plot points for each barcode
    for barcode in finite_bars:
        color = DIM_COLORS.get(barcode.dimension, "#6b7280")
        cx = scale_x(barcode.birth)
        cy = scale_y(barcode.death)
        radius = max(3, min(8, 3 + barcode.persistence * 5))
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="{color}" opacity="0.7" />')

    # Legend
    legend_x = margin + 10
    legend_y = margin + 20
    present_dims = sorted(set(b.dimension for b in finite_bars))
    for i, dim in enumerate(present_dims):
        color = DIM_COLORS.get(dim, "#6b7280")
        label = DIM_LABELS.get(dim, f"H{dim}")
        y = legend_y + i * 20
        parts.append(f'<circle cx="{legend_x}" cy="{y}" r="5" fill="{color}" opacity="0.7" />')
        parts.append(f'<text x="{legend_x + 10}" y="{y + 4}" font-size="11" fill="#374151">{label}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


def generate_barcode_svg(
    diagram: PersistenceDiagram,
    width: int = 600,
    height: int = 400,
    title: str = "Persistence Barcode",
) -> str:
    """Generate an SVG barcode diagram.

    Each barcode is drawn as a horizontal line from birth to death.

    Args:
        diagram: The persistence diagram to visualize.
        width: SVG width in pixels.
        height: SVG height in pixels.
        title: Title for the diagram.

    Returns:
        SVG string.
    """
    margin = 60
    plot_width = width - 2 * margin
    plot_height = height - 2 * margin

    bars = sorted(diagram.barcodes, key=lambda b: (b.dimension, b.birth))

    if not bars:
        return _empty_svg(width, height, title, "No topological features detected")

    # Determine range
    finite_deaths = [b.death for b in bars if b.is_finite]
    max_val = max(finite_deaths) if finite_deaths else max(b.birth for b in bars)
    max_val = max(max_val, 0.1) * 1.1

    n_bars = len(bars)
    bar_height = max(2, min(10, plot_height / (n_bars + 1)))

    def scale_x(val: float) -> float:
        return margin + (val / max_val) * plot_width

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">')
    parts.append(f'<rect width="{width}" height="{height}" fill="#fafafa" />')
    parts.append(f'<text x="{width // 2}" y="25" text-anchor="middle" font-size="14" font-weight="bold" fill="#1f2937">{title}</text>')

    # X-axis
    parts.append(f'<line x1="{margin}" y1="{height - margin}" x2="{margin + plot_width}" y2="{height - margin}" stroke="#374151" />')
    parts.append(f'<text x="{width // 2}" y="{height - 10}" text-anchor="middle" font-size="11" fill="#6b7280">Filtration Value</text>')

    # Ticks
    num_ticks = 5
    for i in range(num_ticks + 1):
        val = (i / num_ticks) * max_val
        x = scale_x(val)
        parts.append(f'<line x1="{x}" y1="{height - margin}" x2="{x}" y2="{height - margin + 5}" stroke="#9ca3af" />')
        parts.append(f'<text x="{x}" y="{height - margin + 18}" text-anchor="middle" font-size="9" fill="#6b7280">{val:.1f}</text>')

    # Draw bars
    for i, barcode in enumerate(bars):
        y = margin + 10 + i * bar_height * 1.5
        if y > height - margin:
            break

        color = DIM_COLORS.get(barcode.dimension, "#6b7280")
        x_start = scale_x(barcode.birth)

        if barcode.is_finite:
            x_end = scale_x(barcode.death)
        else:
            x_end = scale_x(max_val)
            # Arrow for infinite bar
            parts.append(f'<polygon points="{x_end},{y - 3} {x_end + 6},{y} {x_end},{y + 3}" fill="{color}" />')

        parts.append(f'<line x1="{x_start:.1f}" y1="{y:.1f}" x2="{x_end:.1f}" y2="{y:.1f}" stroke="{color}" stroke-width="{bar_height:.1f}" stroke-linecap="round" />')

    parts.append("</svg>")
    return "\n".join(parts)


def _empty_svg(width: int, height: int, title: str, message: str) -> str:
    """Generate an empty SVG with a message."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<rect width="{width}" height="{height}" fill="#fafafa" />
<text x="{width // 2}" y="{height // 2 - 10}" text-anchor="middle" font-size="14" font-weight="bold" fill="#1f2937">{title}</text>
<text x="{width // 2}" y="{height // 2 + 15}" text-anchor="middle" font-size="12" fill="#6b7280">{message}</text>
</svg>'''
