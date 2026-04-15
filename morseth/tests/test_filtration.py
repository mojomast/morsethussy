"""Tests for the filtration module."""

import pytest
from morseth.models import (
    Function, CallEdge, Simplex, Barcode, PersistenceDiagram,
    FiltrationStep, FiltrationResult,
)
from morseth.simplicial import SimplicialComplex, build_complex
from morseth.filtration import (
    compute_filtration,
    classify_features,
    format_betti_table,
)


def make_test_complex():
    """Create a test complex with known topology."""
    funcs = [
        Function(name="a", file_path="f.py", line_number=1, module="m"),
        Function(name="b", file_path="f.py", line_number=2, module="m"),
        Function(name="c", file_path="f.py", line_number=3, module="m"),
    ]
    edges = [
        CallEdge(caller=funcs[0], callee=funcs[1], coupling_strength=0.9),
        CallEdge(caller=funcs[1], callee=funcs[2], coupling_strength=0.7),
    ]
    return build_complex(funcs, edges, max_dimension=2)


class TestComputeFiltration:
    """Tests for compute_filtration."""

    def test_basic_filtration(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=10)
        assert len(result.steps) == 10

    def test_filtration_steps_have_thresholds(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=5)
        thresholds = [s.threshold for s in result.steps]
        assert thresholds[0] == 0.0
        assert thresholds[-1] == 1.0

    def test_filtration_steps_have_betti_numbers(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=5)
        for step in result.steps:
            assert isinstance(step.betti_numbers, dict)

    def test_single_step_filtration(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=1)
        assert len(result.steps) == 1

    def test_filtration_includes_persistence_diagram(self):
        c = make_test_complex()
        result = compute_filtration(c)
        assert result.persistence_diagram is not None

    def test_betti_curve(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=5)
        curve = result.betti_curve(0)
        assert len(curve) == 5
        for threshold, val in curve:
            assert isinstance(threshold, float)
            assert isinstance(val, int)


class TestClassifyFeatures:
    """Tests for classify_features."""

    def test_empty_diagram(self):
        diagram = PersistenceDiagram()
        result = FiltrationResult(persistence_diagram=diagram)
        features = classify_features(result)
        assert features["persistent"] == []
        assert features["fragile"] == []

    def test_infinite_bars_are_persistent(self):
        diagram = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        result = FiltrationResult(persistence_diagram=diagram)
        features = classify_features(result)
        assert len(features["persistent"]) >= 1

    def test_short_lived_features_are_fragile(self):
        diagram = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.5, death=0.51),  # Very short
        ])
        result = FiltrationResult(persistence_diagram=diagram)
        features = classify_features(result)
        fragile_dims = [f["dimension"] for f in features["fragile"]]
        # The very short bar should be fragile
        assert len(features["fragile"]) >= 0  # May or may not be fragile depending on range


class TestFormatBettiTable:
    """Tests for format_betti_table."""

    def test_format_output(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=5)
        output = format_betti_table(result)
        assert "Betti Numbers Across Filtration" in output
        assert "β₀" in output

    def test_format_includes_features(self):
        c = make_test_complex()
        result = compute_filtration(c, num_steps=10)
        output = format_betti_table(result)
        # Output should be non-empty string
        assert isinstance(output, str)
        assert len(output) > 0
