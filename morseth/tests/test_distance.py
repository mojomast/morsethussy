"""Tests for the distance module."""

import pytest
from morseth.models import Barcode, PersistenceDiagram
from morseth.distance import bottleneck_distance, wasserstein_distance


class TestBottleneckDistance:
    """Tests for bottleneck_distance."""

    def test_identical_diagrams(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        dist = bottleneck_distance(d, d)
        assert dist == pytest.approx(0.0)

    def test_empty_diagrams(self):
        d1 = PersistenceDiagram()
        d2 = PersistenceDiagram()
        dist = bottleneck_distance(d1, d2)
        assert dist == 0.0

    def test_one_empty_diagram(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        d2 = PersistenceDiagram()
        dist = bottleneck_distance(d1, d2)
        # Distance should be cost of matching to diagonal
        assert dist > 0.0

    def test_different_diagrams(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.5),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=0, birth=0.0, death=0.8),
        ])
        dist = bottleneck_distance(d1, d2)
        assert dist > 0.0

    def test_filter_by_dimension(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        # Only H0: identical, distance 0
        dist_h0 = bottleneck_distance(d1, d2, dimension=0)
        assert dist_h0 == pytest.approx(0.0)

    def test_symmetry(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.3),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.7),
        ])
        dist12 = bottleneck_distance(d1, d2)
        dist21 = bottleneck_distance(d2, d1)
        assert dist12 == pytest.approx(dist21)


class TestWassersteinDistance:
    """Tests for wasserstein_distance."""

    def test_identical_diagrams(self):
        d = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        dist = wasserstein_distance(d, d)
        assert dist == pytest.approx(0.0)

    def test_empty_diagrams(self):
        d1 = PersistenceDiagram()
        d2 = PersistenceDiagram()
        dist = wasserstein_distance(d1, d2)
        assert dist == 0.0

    def test_different_diagrams(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.3),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.7),
        ])
        dist = wasserstein_distance(d1, d2)
        assert dist > 0.0

    def test_wasserstein_p1_vs_p2(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.3),
            Barcode(dimension=0, birth=0.1, death=0.5),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=0.6),
            Barcode(dimension=0, birth=0.2, death=0.9),
        ])
        dist1 = wasserstein_distance(d1, d2, p=1)
        dist2 = wasserstein_distance(d1, d2, p=2)
        # Both should be positive and different
        assert dist1 > 0.0
        assert dist2 > 0.0

    def test_filter_by_dimension(self):
        d1 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
            Barcode(dimension=1, birth=0.2, death=0.8),
        ])
        d2 = PersistenceDiagram(barcodes=[
            Barcode(dimension=0, birth=0.0, death=float("inf")),
        ])
        dist_h0 = wasserstein_distance(d1, d2, dimension=0)
        assert dist_h0 == pytest.approx(0.0)
