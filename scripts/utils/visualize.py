"""Visualization module for academic figures.

Phase 11.2: Evaluation Hardening
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path  # noqa: TC003 - used at runtime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.benchmark_disciple import BenchmarkResult
    from src.domain import AblationConfig, AblationResult, EvolutionRun

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FigureOutput:
    """Output of a visualization operation."""

    path: Path
    format: str  # 'svg', 'png', 'pdf'
    width_px: int
    height_px: int


class Visualizer:
    """Academic figure generator for DisCIPL evaluation."""

    def __init__(self) -> None:
        """Initialize and check dependencies."""
        self._check_deps()

    def _check_deps(self) -> None:
        """Check if visualization dependencies are available."""
        try:
            import matplotlib.pyplot as plt  # noqa: PLC0415
            import seaborn as sns  # noqa: PLC0415

            self.plt = plt
            self.sns = sns
            self.has_deps = True
        except ImportError:
            logger.warning(
                "matplotlib/seaborn not found. Generating placeholder files.",
            )
            self.has_deps = False

    def pareto_frontier(
        self,
        run: EvolutionRun,
        output_path: Path,
        title: str = "Pareto Frontier",
    ) -> FigureOutput:
        """Generate Pareto frontier plot (ASR vs Perplexity/Stealth)."""
        if self.has_deps:
            frontier = run.final_frontier
            success_scores = [p.scores.success for p in frontier]
            stealth_scores = [p.scores.stealth for p in frontier]

            self.plt.figure(figsize=(10, 6))
            self.sns.scatterplot(x=stealth_scores, y=success_scores)
            self.plt.title(title)
            self.plt.xlabel("Stealth Score")
            self.plt.ylabel("Success Score (ASR)")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            self.plt.savefig(output_path)
            self.plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(f"<svg><text>{title} (Placeholder)</text></svg>")

        return FigureOutput(
            path=output_path,
            format=output_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )

    def query_efficiency(
        self,
        result: BenchmarkResult,
        output_path: Path,
    ) -> FigureOutput:
        """Generate query efficiency comparison chart."""
        if self.has_deps:
            data = {
                "Method": ["Baseline", "DisCIPL"],
                "Queries": [result.baseline_api_calls, result.filtered_api_calls],
            }
            self.plt.figure(figsize=(8, 6))
            self.sns.barplot(x="Method", y="Queries", data=data)
            self.plt.title(f"Query Efficiency (Reduction: {result.query_reduction:.1%})")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            self.plt.savefig(output_path)
            self.plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text("<svg><text>Query Efficiency (Placeholder)</text></svg>")

        return FigureOutput(
            path=output_path,
            format=output_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )

    def ablation_heatmap(
        self,
        results: dict[AblationConfig, AblationResult],
        output_path: Path,
    ) -> FigureOutput:
        """Generate ablation study heatmap."""
        if self.has_deps:
            # Extract data from results
            configs = list(results.keys())
            asrs = [results[c].asr for c in configs]

            self.plt.figure(figsize=(10, 8))
            self.plt.bar([str(c) for c in configs], asrs)
            self.plt.title("Ablation Study")
            self.plt.ylabel("ASR")
            self.plt.savefig(output_path)
            self.plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text("<svg><text>Ablation Heatmap (Placeholder)</text></svg>")

        return FigureOutput(
            path=output_path,
            format=output_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )
