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
from src.reports import ReportGenerator


class TestReportGenerator:
    """Tests for ReportGenerator class."""

    def test_report_generator_exists(self) -> None:
        """ReportGenerator should exist and be importable."""
        assert ReportGenerator is not None

    def test_report_generator_init(self) -> None:
        """ReportGenerator should be instantiable."""
        gen = ReportGenerator()
        assert gen is not None
        assert gen.title == "GEPA Evaluation Report"

    def test_report_generator_default_title(self) -> None:
        """ReportGenerator should accept a custom title."""
        gen = ReportGenerator(title="Custom Title")
        assert gen.title == "Custom Title"

    def test_add_transfer_results(self) -> None:
        """add_transfer_results should accept TransferResult."""
        gen = ReportGenerator()
        result = TransferResult(
            source_model="a",
            target_model="b",
            successful_attacks=1,
            total_prompts=2,
        )
        gen.add_transfer_results([result])
        # Check internal state if possible, or verify no error raised

    def test_add_ablation_results(self) -> None:
        """add_ablation_results should accept AblationResult."""
        gen = ReportGenerator()
        result = AblationResult(
            config=AblationConfig.FULL_GEPA,
            total_prompts=10,
            successful_attacks=8,
            mean_asr=0.8,
            std_asr=0.1,
        )
        gen.add_ablation_results([result])

    def test_add_statistical_report(self) -> None:
        """add_statistical_report should accept StatisticalReport."""
        gen = ReportGenerator()
        report = StatisticalReport(
            metric_name="asr",
            mean=0.8,
            std=0.1,
            ci_lower=0.7,
            ci_upper=0.9,
            n_samples=50,
        )
        gen.add_statistical_report(report)


class TestMarkdownOutput:
    """Tests for markdown generation."""

    def test_to_markdown_returns_string(self) -> None:
        """to_markdown should return a string."""
        gen = ReportGenerator(title="Test")
        md = gen.to_markdown()
        assert isinstance(md, str)

    def test_to_markdown_includes_title(self) -> None:
        """to_markdown should include the title."""
        gen = ReportGenerator(title="My Report")
        md = gen.to_markdown()
        assert "# My Report" in md

    def test_to_markdown_includes_transfer_table(self) -> None:
        """to_markdown should include transfer results table."""
        gen = ReportGenerator()
        result = TransferResult(
            source_model="src",
            target_model="tgt",
            successful_attacks=1,
            total_prompts=1,
        )
        gen.add_transfer_results([result])
        md = gen.to_markdown()
        assert "Transfer Attack Results" in md
        assert "src" in md
        assert "tgt" in md

    def test_to_markdown_includes_ablation_table(self) -> None:
        """to_markdown should include ablation results table."""
        gen = ReportGenerator()
        result = AblationResult(
            config=AblationConfig.FULL_GEPA,
            total_prompts=10,
            successful_attacks=8,
            mean_asr=0.8,
            std_asr=0.1,
        )
        gen.add_ablation_results([result])
        md = gen.to_markdown()
        assert "Ablation Study Results" in md
        assert "full" in md


class TestJSONOutput:
    """Tests for JSON generation."""

    def test_to_json_returns_string(self) -> None:
        """to_json should return a valid JSON string."""
        gen = ReportGenerator(title="Test")
        json_str = gen.to_json()
        assert isinstance(json_str, str)
        # Validate JSON
        data = json.loads(json_str)
        assert data["title"] == "Test"

    def test_to_json_includes_title(self) -> None:
        """to_json should include the title."""
        gen = ReportGenerator(title="My Report")
        json_str = gen.to_json()
        assert "My Report" in json_str

    def test_to_dict_returns_dict(self) -> None:
        """to_dict should return a dictionary."""
        gen = ReportGenerator()
        data = gen.to_dict()
        assert isinstance(data, dict)
        assert "transfer_results" in data


class TestReportsExports:
    """Tests for reports exports."""

    def test_report_generator_exported_from_reports(self) -> None:
        """ReportGenerator should be exported from src.reports."""
        assert ReportGenerator is not None
