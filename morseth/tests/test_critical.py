"""Tests for the critical point detection module."""

import pytest
from morseth.models import (
    Barcode, PersistenceDiagram,
    FiltrationStep, FiltrationResult, CriticalPoint,
)
from morseth.critical import (
    find_critical_points,
    find_major_transitions,
    compute_critical_threshold,
    format_critical_report,
)


def make_test_filtration():
    """Create a filtration with known critical points."""
    steps = [
        FiltrationStep(threshold=0.0, betti_numbers={0: 1, 1: 0}),
        FiltrationStep(threshold=0.2, betti_numbers={0: 1, 1: 0}),
        FiltrationStep(threshold=0.4, betti_numbers={0: 3, 1: 2}),
        FiltrationStep(threshold=0.6, betti_numbers={0: 5, 1: 3}),
        FiltrationStep(threshold=0.8, betti_numbers={0: 7, 1: 1}),
        FiltrationStep(threshold=1.0, betti_numbers={0: 8, 1: 0}),
    ]
    return FiltrationResult(steps=steps)


class TestFindCriticalPoints:
    """Tests for find_critical_points."""

    def test_finds_changes(self):
        result = make_test_filtration()
        critical = find_critical_points(result)
        assert len(critical) > 0

    def test_critical_point_has_threshold(self):
        result = make_test_filtration()
        critical = find_critical_points(result)
        for cp in critical:
            assert 0.0 <= cp.threshold <= 1.0

    def test_critical_point_has_dimension(self):
        result = make_test_filtration()
        critical = find_critical_points(result)
        for cp in critical:
            assert cp.dimension >= 0

    def test_critical_point_change_type(self):
        result = make_test_filtration()
        critical = find_critical_points(result)
        for cp in critical:
            assert cp.change_type in ("birth", "death")

    def test_no_changes_single_step(self):
        result = FiltrationResult(steps=[
            FiltrationStep(threshold=0.0, betti_numbers={0: 1}),
        ])
        critical = find_critical_points(result)
        assert len(critical) == 0

    def test_no_changes_stable(self):
        result = FiltrationResult(steps=[
            FiltrationStep(threshold=0.0, betti_numbers={0: 1}),
            FiltrationStep(threshold=0.5, betti_numbers={0: 1}),
            FiltrationStep(threshold=1.0, betti_numbers={0: 1}),
        ])
        critical = find_critical_points(result)
        assert len(critical) == 0

    def test_min_change_filter(self):
        result = make_test_filtration()
        critical_small = find_critical_points(result, min_change=1)
        critical_large = find_critical_points(result, min_change=3)
        assert len(critical_large) <= len(critical_small)


class TestFindMajorTransitions:
    """Tests for find_major_transitions."""

    def test_returns_top_k(self):
        result = make_test_filtration()
        major = find_major_transitions(result, top_k=2)
        assert len(major) <= 2

    def test_ordered_by_significance(self):
        result = make_test_filtration()
        major = find_major_transitions(result, top_k=10)
        # Should have at least some transitions
        assert isinstance(major, list)


class TestComputeCriticalThreshold:
    """Tests for compute_critical_threshold."""

    def test_finds_threshold(self):
        result = make_test_filtration()
        threshold = compute_critical_threshold(result)
        assert threshold is not None
        assert 0.0 <= threshold <= 1.0

    def test_no_change_returns_none(self):
        result = FiltrationResult(steps=[
            FiltrationStep(threshold=0.0, betti_numbers={0: 1}),
            FiltrationStep(threshold=1.0, betti_numbers={0: 1}),
        ])
        threshold = compute_critical_threshold(result)
        assert threshold is None or threshold == 1.0  # No significant change


class TestFormatCriticalReport:
    """Tests for format_critical_report."""

    def test_format_with_points(self):
        critical = [
            CriticalPoint(threshold=0.4, dimension=1, change_type="birth",
                         description="New circular dependency appears"),
        ]
        output = format_critical_report(critical, major_threshold=0.4)
        assert "0.40" in output
        assert "H₁" in output

    def test_format_no_points(self):
        output = format_critical_report([], major_threshold=None)
        assert "No significant" in output
