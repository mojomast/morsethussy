"""Tests for the drift module."""

import pytest
from datetime import datetime, timezone
from morseth.models import DriftEntry, DriftResult
from morseth.drift import format_drift_report, _compute_total_drift


class TestComputeTotalDrift:
    """Tests for _compute_total_drift."""

    def test_no_entries(self):
        drift = _compute_total_drift([], "bottleneck")
        assert drift == 0.0

    def test_single_entry(self):
        entries = [DriftEntry(betti_numbers={0: 1})]
        drift = _compute_total_drift(entries, "bottleneck")
        assert drift == 0.0

    def test_stable_entries(self):
        entries = [
            DriftEntry(betti_numbers={0: 3, 1: 1}),
            DriftEntry(betti_numbers={0: 3, 1: 1}),
            DriftEntry(betti_numbers={0: 3, 1: 1}),
        ]
        drift = _compute_total_drift(entries, "bottleneck")
        assert drift == 0.0

    def test_changing_entries(self):
        entries = [
            DriftEntry(betti_numbers={0: 1, 1: 0}),
            DriftEntry(betti_numbers={0: 3, 1: 2}),
            DriftEntry(betti_numbers={0: 5, 1: 1}),
        ]
        drift = _compute_total_drift(entries, "bottleneck")
        assert drift > 0.0


class TestFormatDriftReport:
    """Tests for format_drift_report."""

    def test_empty_drift(self):
        result = DriftResult(entries=[], total_drift=0.0)
        output = format_drift_report(result)
        assert "No commits" in output

    def test_with_entries(self):
        entries = [
            DriftEntry(
                timestamp=datetime.now(timezone.utc),
                betti_numbers={0: 3, 1: 1},
                commit_hash="abc123",
            ),
        ]
        result = DriftResult(entries=entries, total_drift=0.5, drift_metric="bottleneck")
        output = format_drift_report(result)
        assert "Total Drift" in output
        assert "β₀" in output

    def test_long_history_truncated(self):
        entries = [
            DriftEntry(
                timestamp=datetime.now(timezone.utc),
                betti_numbers={0: i},
                commit_hash=f"commit{i}",
            )
            for i in range(20)
        ]
        result = DriftResult(entries=entries, total_drift=5.0)
        output = format_drift_report(result)
        assert "..." in output  # Should truncate
