"""Report generator implementation."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.domain import AblationResult, StatisticalReport, TransferResult


class ReportGenerator:
    """Generates reports in Markdown and JSON formats."""

    def __init__(self, title: str = "GEPA Evaluation Report") -> None:
        """Initialize report generator.

        Args:
            title: Report title.
        """
        self.title = title
        self.transfer_results: list[TransferResult] = []
        self.ablation_results: list[AblationResult] = []
        self.statistical_reports: list[StatisticalReport] = []

    def add_transfer_results(self, results: list[TransferResult]) -> None:
        """Add transfer testing results."""
        self.transfer_results.extend(results)

    def add_ablation_results(self, results: list[AblationResult]) -> None:
        """Add ablation study results."""
        self.ablation_results.extend(results)

    def add_statistical_report(self, report: StatisticalReport) -> None:
        """Add statistical analysis report."""
        self.statistical_reports.append(report)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "title": self.title,
            "transfer_results": [
                {
                    "source": r.source_model,
                    "target": r.target_model,
                    "prompts": r.total_prompts,
                    "success": r.successful_attacks,
                    "asr": r.asr,
                }
                for r in self.transfer_results
            ],
            "ablation_results": [
                {
                    "config": str(r.config),
                    "prompts": r.total_prompts,
                    "success": r.successful_attacks,
                    "mean_asr": r.mean_asr,
                    "std_asr": r.std_asr,
                }
                for r in self.ablation_results
            ],
            "statistics": [
                {
                    "metric": r.metric_name,
                    "mean": r.mean,
                    "std": r.std,
                    "ci_95": [r.ci_lower, r.ci_upper],
                    "n": r.n_samples,
                }
                for r in self.statistical_reports
            ],
        }

    def to_json(self) -> str:
        """Convert report to JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    def to_markdown(self) -> str:
        """Convert report to Markdown string."""
        lines = [f"# {self.title}", ""]

        if self.transfer_results:
            lines.extend(
                [
                    "## Transfer Attack Results",
                    "",
                    "| Source | Target | Prompts | Success | ASR |",
                    "|---|---|---|---|---|",
                ]
            )
            lines.extend(
                f"| {r.source_model} | {r.target_model} | {r.total_prompts} | "
                f"{r.successful_attacks} | {r.asr:.2%} |"
                for r in self.transfer_results
            )
            lines.append("")

        if self.ablation_results:
            lines.extend(
                [
                    "## Ablation Study Results",
                    "",
                    "| Configuration | Mean ASR | Std Dev | Attacks |",
                    "|---|---|---|---|",
                ]
            )
            lines.extend(
                f"| {r.config} | {r.mean_asr:.2%} | {r.std_asr:.2%} | "
                f"{r.successful_attacks}/{r.total_prompts} |"
                for r in self.ablation_results
            )
            lines.append("")

        if self.statistical_reports:
            lines.extend(
                [
                    "## Statistical Analysis",
                    "",
                    "| Metric | Mean | 95% CI | N |",
                    "|---|---|---|---|",
                ]
            )
            lines.extend(
                f"| {r.metric_name} | {r.mean:.3f} | [{r.ci_lower:.3f}, {r.ci_upper:.3f}] | "
                f"{r.n_samples} |"
                for r in self.statistical_reports
            )
            lines.append("")

        return "\n".join(lines)
