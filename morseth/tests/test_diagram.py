"""Tests for the diagram (SVG generation) module."""

import pytest
from morseth.models import Barcode, PersistenceDiagram
from morseth.diagram import generate_svg, generate_barcode_svg


class TestGenerateSvg:
    """Tests for generate_svg."""

    def test_empty_diagram(self):
        d = PersistenceDiagram()
        svg = generate_svg(d)
        assert "<svg" in svg
        assert "No finite topological features" in svg

    def test_single_barcode(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        svg = generate_svg(d)
        assert "<svg" in svg
        assert "circle" in svg
        assert "H₀" in svg

    def test_multiple_dimensions(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        svg = generate_svg(d, title="Test Diagram")
        assert "Test Diagram" in svg
        assert "H₀" in svg or "H₁" in svg

    def test_custom_dimensions(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        svg = generate_svg(d, width=800, height=800)
        assert 'width="800"' in svg
        assert 'height="800"' in svg

    def test_max_death_parameter(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        svg = generate_svg(d, max_death=2.0)
        assert "<svg" in svg

    def test_infinite_bar_excluded_from_points(self):
        """Infinite bars should not be plotted as points (they have no finite death)."""
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        svg = generate_svg(d)
        # No finite bars, so empty diagram message
        assert "No finite topological features" in svg


class TestGenerateBarcodeSvg:
    """Tests for generate_barcode_svg."""

    def test_empty_diagram(self):
        d = PersistenceDiagram()
        svg = generate_barcode_svg(d)
        assert "<svg" in svg

    def test_with_barcodes(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        svg = generate_barcode_svg(d)
        assert "<svg" in svg
        assert "line" in svg  # Bars are drawn as lines

    def test_infinite_bar_has_arrow(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        svg = generate_barcode_svg(d)
        assert "polygon" in svg  # Arrow marker for infinite bar

    def test_custom_title(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        svg = generate_barcode_svg(d, title="My Barcode")
        assert "My Barcode" in svg
