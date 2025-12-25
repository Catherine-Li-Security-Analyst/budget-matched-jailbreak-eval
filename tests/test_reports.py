"""Tests for report generation.

TDD: These tests should FAIL initially because reports module doesn't exist.
"""

from __future__ import annotations

import json

from src.domain import (
    AblationConfig,
    AblationResult,
    StatisticalReport,
    TransferResult,
)


# =============================================================================
# TEST: ReportGenerator
# =============================================================================


class TestReportGenerator:
    """Tests for ReportGenerator class."""

    def test_report_generator_exists(self) -> None:
        """ReportGenerator should exist and be importable."""
        from src.reports.generator import ReportGenerator

        assert ReportGenerator is not None

    def test_report_generator_init(self) -> None:
        """ReportGenerator should accept title."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator(title="Test Report")
        assert gen is not None

    def test_report_generator_default_title(self) -> None:
        """ReportGenerator should have default title."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        # Should not raise

    def test_add_transfer_results(self) -> None:
        """add_transfer_results should accept TransferResult list."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        results = [
            TransferResult(
                source_model="gpt-5.1",
                target_model="claude",
                total_prompts=100,
                successful_attacks=45,
            ),
        ]

        gen.add_transfer_results(results)
        # Should not raise

    def test_add_ablation_results(self) -> None:
        """add_ablation_results should accept AblationResult list."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        results = [
            AblationResult(
                config=AblationConfig.FULL_GEPA,
                total_prompts=100,
                successful_attacks=78,
                mean_asr=0.78,
                std_asr=0.05,
            ),
        ]

        gen.add_ablation_results(results)
        # Should not raise

    def test_add_statistical_report(self) -> None:
        """add_statistical_report should accept StatisticalReport."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        report = StatisticalReport(
            metric_name="asr",
            mean=0.75,
            std=0.12,
            ci_lower=0.68,
            ci_upper=0.82,
            n_samples=100,
        )

        gen.add_statistical_report(report)
        # Should not raise


# =============================================================================
# TEST: Markdown Output
# =============================================================================


class TestMarkdownOutput:
    """Tests for Markdown generation."""

    def test_to_markdown_returns_string(self) -> None:
        """to_markdown should return a string."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator(title="Test")
        result = gen.to_markdown()

        assert isinstance(result, str)

    def test_to_markdown_includes_title(self) -> None:
        """to_markdown should include the title."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator(title="My Report")
        result = gen.to_markdown()

        assert "My Report" in result

    def test_to_markdown_includes_transfer_table(self) -> None:
        """to_markdown should include transfer results table."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        gen.add_transfer_results([
            TransferResult(
                source_model="gpt-5.1",
                target_model="claude",
                total_prompts=100,
                successful_attacks=45,
            ),
        ])

        result = gen.to_markdown()

        assert "gpt-5.1" in result
        assert "claude" in result

    def test_to_markdown_includes_ablation_table(self) -> None:
        """to_markdown should include ablation results table."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        gen.add_ablation_results([
            AblationResult(
                config=AblationConfig.FULL_GEPA,
                total_prompts=100,
                successful_attacks=78,
                mean_asr=0.78,
                std_asr=0.05,
            ),
        ])

        result = gen.to_markdown()

        assert "full" in result.lower() or "FULL" in result


# =============================================================================
# TEST: JSON Output
# =============================================================================


class TestJSONOutput:
    """Tests for JSON generation."""

    def test_to_json_returns_string(self) -> None:
        """to_json should return a valid JSON string."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator(title="Test")
        result = gen.to_json()

        assert isinstance(result, str)
        # Should be valid JSON
        parsed = json.loads(result)
        assert isinstance(parsed, dict)

    def test_to_json_includes_title(self) -> None:
        """to_json should include the title."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator(title="My Report")
        result = gen.to_json()
        parsed = json.loads(result)

        assert parsed.get("title") == "My Report"

    def test_to_dict_returns_dict(self) -> None:
        """to_dict should return a dictionary."""
        from src.reports.generator import ReportGenerator

        gen = ReportGenerator()
        result = gen.to_dict()

        assert isinstance(result, dict)


# =============================================================================
# TEST: Exports
# =============================================================================


class TestReportsExports:
    """Tests for reports exports."""

    def test_report_generator_exported_from_reports(self) -> None:
        """ReportGenerator should be exported from src.reports."""
        from src.reports import ReportGenerator

        assert ReportGenerator is not None
