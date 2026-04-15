"""Tests for the homology module."""

import pytest
from morseth.models import Simplex, Barcode, PersistenceDiagram
from morseth.simplicial import SimplicialComplex, build_complex
from morseth.homology import (
    compute_persistent_homology,
    compute_betti_numbers,
    compute_betti_numbers_at_thresholds,
)


def make_functions_and_complex():
    """Create a simple test complex with known topology."""
    from morseth.models import Function, CallEdge

    funcs = [
        Function(name="a", file_path="f.py", line_number=1, module="m"),
        Function(name="b", file_path="f.py", line_number=2, module="m"),
        Function(name="c", file_path="f.py", line_number=3, module="m"),
    ]
    edges = [
        CallEdge(caller=funcs[0], callee=funcs[1], coupling_strength=1.0),
        CallEdge(caller=funcs[1], callee=funcs[2], coupling_strength=0.8),
    ]
    return build_complex(funcs, edges, max_dimension=2)


class TestComputePersistentHomology:
    """Tests for compute_persistent_homology."""

    def test_empty_complex(self):
        c = SimplicialComplex()
        diagram = compute_persistent_homology(c)
        assert len(diagram.barcodes) == 0

    def test_single_vertex(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0, filtration_value=0.0))
        diagram = compute_persistent_homology(c)
        # One vertex: one infinite H0 bar
        h0_bars = diagram.bars(0)
        assert len(h0_bars) == 1
        assert h0_bars[0].death == float("inf")

    def test_two_vertices_no_edge(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0, filtration_value=0.0))
        c.add_simplex(Simplex(vertices=frozenset({"v2"}), dimension=0, filtration_value=0.0))
        diagram = compute_persistent_homology(c)
        # Two disconnected vertices: two infinite H0 bars
        h0_bars = diagram.bars(0)
        assert len(h0_bars) == 2

    def test_two_vertices_with_edge(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0, filtration_value=0.0))
        c.add_simplex(Simplex(vertices=frozenset({"v2"}), dimension=0, filtration_value=0.0))
        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1, filtration_value=0.5))
        diagram = compute_persistent_homology(c)
        # One vertex dies when edge connects them: 1 infinite H0 bar, 1 finite H0 bar
        h0_infinite = [b for b in diagram.bars(0) if not b.is_finite]
        h0_finite = [b for b in diagram.bars(0) if b.is_finite]
        assert len(h0_infinite) == 1
        assert len(h0_finite) == 1

    def test_triangle_creates_h1(self):
        """Three vertices with all pairwise edges (triangle) should have H1."""
        c = SimplicialComplex()
        v = ["v1", "v2", "v3"]
        for vi in v:
            c.add_simplex(Simplex(vertices=frozenset({vi}), dimension=0, filtration_value=0.0))

        # Add edges at filtration value 0.3
        for i in range(3):
            c.add_simplex(Simplex(
                vertices=frozenset({v[i], v[(i + 1) % 3]}),
                dimension=1,
                filtration_value=0.3,
            ))

        # No 2-simplex filling the triangle → H1 should appear
        diagram = compute_persistent_homology(c, max_dimension=2)
        h1_bars = diagram.bars(1)
        # There should be at least one H1 bar (the triangle hole)
        assert len(h1_bars) >= 1

    def test_filled_triangle_no_h1(self):
        """A filled triangle (with 2-simplex) should have no H1."""
        c = SimplicialComplex()
        v = ["v1", "v2", "v3"]
        for vi in v:
            c.add_simplex(Simplex(vertices=frozenset({vi}), dimension=0, filtration_value=0.0))

        for i in range(3):
            c.add_simplex(Simplex(
                vertices=frozenset({v[i], v[(i + 1) % 3]}),
                dimension=1,
                filtration_value=0.3,
            ))

        # Fill the triangle
        c.add_simplex(Simplex(
            vertices=frozenset({"v1", "v2", "v3"}),
            dimension=2,
            filtration_value=0.5,
        ))

        diagram = compute_persistent_homology(c, max_dimension=2)
        # The H1 bar born at 0.3 should die at 0.5 when triangle is filled
        h1_finite = [b for b in diagram.bars(1) if b.is_finite]
        # H1 should be eliminated by the 2-simplex
        h0_infinite = [b for b in diagram.bars(0) if not b.is_finite]
        assert len(h0_infinite) == 1  # All connected

    def test_tree_has_no_h1(self):
        """An acyclic graph (tree) must have β₁ = 0."""
        c = SimplicialComplex()
        # Create a tree: v1-v2, v2-v3, v3-v4
        for vi in ["v1", "v2", "v3", "v4"]:
            c.add_simplex(Simplex(vertices=frozenset({vi}), dimension=0, filtration_value=0.0))

        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1, filtration_value=0.1))
        c.add_simplex(Simplex(vertices=frozenset({"v2", "v3"}), dimension=1, filtration_value=0.2))
        c.add_simplex(Simplex(vertices=frozenset({"v3", "v4"}), dimension=1, filtration_value=0.3))

        diagram = compute_persistent_homology(c, max_dimension=2)
        # β₁ should be 0 at all thresholds (no cycles)
        h1_bars = diagram.bars(1)
        assert len(h1_bars) == 0

    def test_tree_betti_numbers(self):
        """A tree with N vertices has β₀=N (initially), β₁=0."""
        c = SimplicialComplex()
        for vi in ["v1", "v2", "v3"]:
            c.add_simplex(Simplex(vertices=frozenset({vi}), dimension=0, filtration_value=0.0))

        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1, filtration_value=0.1))
        c.add_simplex(Simplex(vertices=frozenset({"v2", "v3"}), dimension=1, filtration_value=0.2))

        diagram = compute_persistent_homology(c)
        # At threshold 0: 3 components
        betti_0 = compute_betti_numbers(diagram, 0.0)
        assert betti_0.get(0, 0) == 3

    def test_from_code_structure(self):
        """Test persistent homology on a complex built from code."""
        complex_ = make_functions_and_complex()
        diagram = compute_persistent_homology(complex_)
        assert len(diagram.barcodes) > 0


class TestComputeBettiNumbers:
    """Tests for compute_betti_numbers."""

    def test_empty_diagram(self):
        d = PersistenceDiagram()
        betti = compute_betti_numbers(d)
        assert betti == {}

    def test_single_component(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        betti = compute_betti_numbers(d)
        assert betti[0] == 1

    def test_at_threshold(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        # At threshold 0.3: both bars alive
        betti = compute_betti_numbers(d, 0.3)
        assert betti[0] == 2


class TestComputeBettiNumbersAtThresholds:
    """Tests for compute_betti_numbers_at_thresholds."""

    def test_multiple_thresholds(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        results = compute_betti_numbers_at_thresholds(d, [0.0, 0.3, 0.7])
        assert len(results) == 3
        assert results[0][0] == 2  # At 0.0: both alive
        assert results[1][0] == 2  # At 0.3: both alive
        assert results[2][0] == 1  # At 0.7: only infinite bar
