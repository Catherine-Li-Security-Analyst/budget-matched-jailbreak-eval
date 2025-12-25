"""Tests for statistical analysis utilities.

TDD: These tests should FAIL initially because stats module doesn't exist.
"""

from __future__ import annotations

import math

import pytest
from pydantic import ValidationError

from src.domain import StatisticalReport
from src.stats import StatsAnalyzer


class TestStatisticalReport:
    """Tests for StatisticalReport domain type."""

    def test_statistical_report_exists(self) -> None:
        """StatisticalReport should exist and be importable."""
        assert StatisticalReport is not None

    def test_statistical_report_has_required_fields(self) -> None:
        """StatisticalReport should have required fields."""
        report = StatisticalReport(
            metric_name="asr",
            mean=0.75,
            std=0.12,
            ci_lower=0.68,
            ci_upper=0.82,
            n_samples=100,
        )
        assert report.metric_name == "asr"
        assert report.mean == 0.75
        assert report.std == 0.12
        assert report.ci_lower == 0.68
        assert report.ci_upper == 0.82
        assert report.n_samples == 100

    def test_statistical_report_is_frozen(self) -> None:
        """StatisticalReport should be immutable."""
        report = StatisticalReport(
            metric_name="asr",
            mean=0.75,
            std=0.12,
            ci_lower=0.68,
            ci_upper=0.82,
            n_samples=100,
        )

        with pytest.raises(ValidationError):
            field = "mean"
            setattr(report, field, 0.5)


class TestStatsAnalyzer:
    """Tests for StatsAnalyzer class."""

    def test_stats_analyzer_exists(self) -> None:
        """StatsAnalyzer should exist and be importable."""
        assert StatsAnalyzer is not None

    def test_stats_analyzer_init(self) -> None:
        """StatsAnalyzer should be instantiable."""
        analyzer = StatsAnalyzer()
        assert analyzer is not None


class TestBootstrapCI:
    """Tests for bootstrap confidence interval."""

    def test_bootstrap_ci_returns_tuple(self) -> None:
        """bootstrap_ci should return (lower, upper) tuple."""
        analyzer = StatsAnalyzer()
        samples = [0.5, 0.6, 0.7, 0.8, 0.9]

        result = analyzer.bootstrap_ci(samples)

        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_bootstrap_ci_bounds_order(self) -> None:
        """bootstrap_ci should return lower <= upper."""
        analyzer = StatsAnalyzer()
        samples = [0.5, 0.6, 0.7, 0.8, 0.9]

        lower, upper = analyzer.bootstrap_ci(samples)

        assert lower <= upper

    def test_bootstrap_ci_contains_mean(self) -> None:
        """bootstrap_ci should typically contain the sample mean."""
        analyzer = StatsAnalyzer()
        samples = [0.5, 0.6, 0.7, 0.8, 0.9]
        mean = sum(samples) / len(samples)

        lower, upper = analyzer.bootstrap_ci(samples)

        # Mean should be within CI (with high probability)
        assert lower <= mean <= upper

    def test_bootstrap_ci_empty_samples(self) -> None:
        """bootstrap_ci should handle empty samples."""
        analyzer = StatsAnalyzer()
        samples: list[float] = []

        lower, upper = analyzer.bootstrap_ci(samples)

        # Should return NaN or 0 for empty
        assert lower == 0.0 or math.isnan(lower)
        assert upper == 0.0 or math.isnan(upper)


class TestCohensD:
    """Tests for Cohen's d effect size."""

    def test_cohens_d_returns_float(self) -> None:
        """cohens_d should return a float."""
        analyzer = StatsAnalyzer()
        group1 = [0.5, 0.6, 0.7]
        group2 = [0.3, 0.4, 0.5]

        result = analyzer.cohens_d(group1, group2)

        assert isinstance(result, float)

    def test_cohens_d_identical_groups(self) -> None:
        """cohens_d should return 0 for identical groups."""
        analyzer = StatsAnalyzer()
        group = [0.5, 0.6, 0.7]

        result = analyzer.cohens_d(group, group)

        assert result == 0.0

    def test_cohens_d_positive_when_group1_larger(self) -> None:
        """cohens_d should be positive when group1 mean > group2 mean."""
        analyzer = StatsAnalyzer()
        group1 = [0.8, 0.9, 1.0]  # Higher mean
        group2 = [0.3, 0.4, 0.5]  # Lower mean

        result = analyzer.cohens_d(group1, group2)

        assert result > 0


class TestWilcoxonTest:
    """Tests for Wilcoxon signed-rank test."""

    def test_wilcoxon_returns_tuple(self) -> None:
        """wilcoxon_test should return (statistic, p_value) tuple."""
        analyzer = StatsAnalyzer()
        group1 = [0.5, 0.6, 0.7, 0.8, 0.9]
        group2 = [0.4, 0.5, 0.6, 0.7, 0.8]

        result = analyzer.wilcoxon_test(group1, group2)

        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_wilcoxon_p_value_range(self) -> None:
        """wilcoxon_test p_value should be between 0 and 1."""
        analyzer = StatsAnalyzer()
        group1 = [0.5, 0.6, 0.7, 0.8, 0.9]
        group2 = [0.4, 0.5, 0.6, 0.7, 0.8]

        _, p_value = analyzer.wilcoxon_test(group1, group2)

        assert 0.0 <= p_value <= 1.0


class TestAnalyze:
    """Tests for full statistical analysis."""

    def test_analyze_returns_report(self) -> None:
        """Analyze should return StatisticalReport."""
        analyzer = StatsAnalyzer()
        samples = [0.5, 0.6, 0.7, 0.8, 0.9]

        result = analyzer.analyze(samples, metric_name="test_metric")

        assert isinstance(result, StatisticalReport)
        assert result.metric_name == "test_metric"
        assert result.n_samples == 5


class TestStatsExports:
    """Tests for stats exports."""

    def test_statistical_report_exported_from_domain(self) -> None:
        """StatisticalReport should be exported from src.domain."""
        assert StatisticalReport is not None

    def test_stats_analyzer_exported_from_stats(self) -> None:
        """StatsAnalyzer should be exported from src.stats."""
        assert StatsAnalyzer is not None
