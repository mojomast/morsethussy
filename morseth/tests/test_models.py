"""Tests for the models module."""

import pytest
from morseth.models import (
    Function,
    CallEdge,
    Simplex,
    Barcode,
    PersistenceDiagram,
    FiltrationStep,
    FiltrationResult,
    CriticalPoint,
    DriftEntry,
    DriftResult,
    AnalysisResult,
)


class TestFunction:
    """Tests for the Function dataclass."""

    def test_basic_function(self):
        f = Function(name="foo", file_path="test.py", line_number=10)
        assert f.name == "foo"
        assert f.module == ""
        assert f.is_method is False

    def test_qualified_name_simple(self):
        f = Function(name="foo", file_path="test.py", line_number=1, module="mod")
        assert f.qualified_name == "mod.foo"

    def test_qualified_name_with_class(self):
        f = Function(
            name="bar", file_path="test.py", line_number=1,
            module="mod", class_name="Cls"
        )
        assert f.qualified_name == "mod.Cls.bar"

    def test_qualified_name_no_module(self):
        f = Function(name="foo", file_path="test.py", line_number=1)
        assert f.qualified_name == "foo"

    def test_method_flag(self):
        f = Function(name="meth", file_path="test.py", line_number=1, is_method=True)
        assert f.is_method is True


class TestCallEdge:
    """Tests for the CallEdge dataclass."""

    def test_basic_edge(self):
        caller = Function(name="a", file_path="f.py", line_number=1)
        callee = Function(name="b", file_path="f.py", line_number=5)
        edge = CallEdge(caller=caller, callee=callee)
        assert edge.coupling_strength == 1.0

    def test_custom_coupling(self):
        caller = Function(name="a", file_path="f.py", line_number=1)
        callee = Function(name="b", file_path="f.py", line_number=5)
        edge = CallEdge(caller=caller, callee=callee, coupling_strength=0.5)
        assert edge.coupling_strength == 0.5


class TestSimplex:
    """Tests for the Simplex dataclass."""

    def test_vertex(self):
        s = Simplex(vertices=frozenset({"f1"}), dimension=0, filtration_value=0.0)
        assert s.dimension == 0
        assert len(s.vertices) == 1

    def test_edge(self):
        s = Simplex(vertices=frozenset({"f1", "f2"}), dimension=1, filtration_value=0.3)
        assert s.dimension == 1
        assert len(s.vertices) == 2

    def test_hash_and_equality(self):
        s1 = Simplex(vertices=frozenset({"f1", "f2"}), dimension=1, filtration_value=0.3)
        s2 = Simplex(vertices=frozenset({"f1", "f2"}), dimension=1, filtration_value=0.5)
        # Equal based on vertices and dimension
        assert s1 == s2
        assert hash(s1) == hash(s2)

    def test_different_simplices_not_equal(self):
        s1 = Simplex(vertices=frozenset({"f1"}), dimension=0)
        s2 = Simplex(vertices=frozenset({"f2"}), dimension=0)
        assert s1 != s2


class TestBarcode:
    """Tests for the Barcode dataclass."""

    def test_finite_barcode(self):
        b = Barcode(dimension=0, birth=0.0, death=0.5)
        assert b.persistence == 0.5
        assert b.is_finite is True

    def test_infinite_barcode(self):
        b = Barcode(dimension=0, birth=0.0, death=float("inf"))
        assert b.persistence == float("inf")
        assert b.is_finite is False

    def test_zero_persistence(self):
        b = Barcode(dimension=1, birth=0.3, death=0.3)
        assert b.persistence == 0.0


class TestPersistenceDiagram:
    """Tests for the PersistenceDiagram dataclass."""

    def test_empty_diagram(self):
        d = PersistenceDiagram()
        assert d.bars() == []
        assert d.bars(0) == []

    def test_bars_by_dimension(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        assert len(d.bars(0)) == 2
        assert len(d.bars(1)) == 1
        assert len(d.bars(2)) == 0

    def test_betti_numbers_at_threshold(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.3),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        # At threshold 0.1: infinite bar alive, finite bar at (0,0.3) alive, H1 bar not yet born
        betti = d.betti_numbers(threshold=0.1)
        assert betti.get(0, 0) == 2  # Both H0 bars alive
        assert betti.get(1, 0) == 0  # H1 not yet born

    def test_betti_numbers_infinite_only(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
            Barcode(dimension=1, birth=0.2, death=float("inf")),
        ])
        betti = d.betti_numbers()  # No threshold = infinite bars only
        assert betti.get(0, 0) == 1
        assert betti.get(1, 0) == 1


class TestFiltrationStep:
    """Tests for FiltrationStep."""

    def test_basic_step(self):
        step = FiltrationStep(threshold=0.5, betti_numbers={0: 3, 1: 1})
        assert step.threshold == 0.5
        assert step.betti_numbers[0] == 3


class TestFiltrationResult:
    """Tests for FiltrationResult."""

    def test_betti_curve(self):
        result = FiltrationResult(steps=[
            FiltrationStep(threshold=0.0, betti_numbers={0: 1, 1: 0}),
            FiltrationStep(threshold=0.5, betti_numbers={0: 3, 1: 2}),
            FiltrationStep(threshold=1.0, betti_numbers={0: 5, 1: 1}),
        ])
        curve = result.betti_curve(0)
        assert curve == [(0.0, 1), (0.5, 3), (1.0, 5)]


class TestAnalysisResult:
    """Tests for AnalysisResult."""

    def test_defaults(self):
        r = AnalysisResult()
        assert r.functions == []
        assert r.call_edges == []
        assert r.language == "python"
        assert r.analyzed_at is not None
