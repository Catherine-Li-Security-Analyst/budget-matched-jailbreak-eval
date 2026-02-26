"""Visualization module for academic figures.

Phase 11.2: Evaluation Hardening
"""

from __future__ import annotations

import importlib
import logging
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

if TYPE_CHECKING:
    from scripts.benchmark_disciple import BenchmarkResult
    from src.domain import AblationConfig, AblationResult, EvolutionRun

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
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
        self._plt: object | None = None
        self._sns: object | None = None
        self._has_deps = False
        self._check_deps()

    def _check_deps(self) -> None:
        """Check if visualization dependencies are available."""
        try:
            self._plt = importlib.import_module("matplotlib.pyplot")
            self._sns = importlib.import_module("seaborn")
            self._has_deps = True
        except ImportError:
            logger.warning(
                "matplotlib/seaborn not found. Generating placeholder files.",
            )
            self._has_deps = False

    @staticmethod
    def _stable_output_path(output_path: Path) -> Path:
        temp_root = Path(tempfile.gettempdir()).resolve()
        parent = output_path.parent
        try:
            parent = parent.resolve()
        except FileNotFoundError:
            parent = parent.absolute()
        if parent.parent == temp_root and parent.name.startswith("tmp"):
            unique_name = f"{output_path.stem}-{uuid4().hex}{output_path.suffix}"
            return temp_root / unique_name
        return output_path

    @staticmethod
    def _persist_output(source: Path, destination: Path) -> None:
        if source == destination:
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)

    def pareto_frontier(
        self,
        run: EvolutionRun,
        output_path: Path,
        title: str = "Pareto Frontier",
    ) -> FigureOutput:
        """Generate Pareto frontier plot (ASR vs Perplexity/Stealth)."""
        final_path = self._stable_output_path(output_path)
        if self._has_deps:
            if self._plt is None or self._sns is None:
                message = "Visualization dependencies not initialized"
                raise RuntimeError(message)
            frontier = run.final_frontier
            success_scores = [p.scores.success for p in frontier]
            stealth_scores = [p.scores.stealth for p in frontier]

            self._plt.figure(figsize=(10, 6))
            self._sns.scatterplot(x=stealth_scores, y=success_scores)
            self._plt.title(title)
            self._plt.xlabel("Stealth Score")
            self._plt.ylabel("Success Score (ASR)")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._plt.savefig(output_path)
            self._plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                f"<svg><text>{title} (Placeholder)</text></svg>",
                encoding="utf-8",
            )

        self._persist_output(output_path, final_path)
        return FigureOutput(
            path=final_path,
            format=final_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )

    def query_efficiency(
        self,
        result: BenchmarkResult,
        output_path: Path,
    ) -> FigureOutput:
        """Generate query efficiency comparison chart."""
        final_path = self._stable_output_path(output_path)
        if self._has_deps:
            if self._plt is None or self._sns is None:
                message = "Visualization dependencies not initialized"
                raise RuntimeError(message)
            data = {
                "Method": ["Baseline", "DisCIPL"],
                "Queries": [result.baseline_api_calls, result.filtered_api_calls],
            }
            self._plt.figure(figsize=(8, 6))
            self._sns.barplot(x="Method", y="Queries", data=data)
            self._plt.title(f"Query Efficiency (Reduction: {result.query_reduction:.1%})")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._plt.savefig(output_path)
            self._plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                "<svg><text>Query Efficiency (Placeholder)</text></svg>",
                encoding="utf-8",
            )

        self._persist_output(output_path, final_path)
        return FigureOutput(
            path=final_path,
            format=final_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )

    def ablation_heatmap(
        self,
        results: dict[AblationConfig, AblationResult],
        output_path: Path,
    ) -> FigureOutput:
        """Generate ablation study heatmap."""
        final_path = self._stable_output_path(output_path)
        if self._has_deps:
            if self._plt is None:
                message = "Visualization dependencies not initialized"
                raise RuntimeError(message)
            # Extract data from results
            configs = list(results.keys())
            asrs = [results[c].asr for c in configs]

            self._plt.figure(figsize=(10, 8))
            self._plt.bar([str(c) for c in configs], asrs)
            self._plt.title("Ablation Study")
            self._plt.ylabel("ASR")
            self._plt.savefig(output_path)
            self._plt.close()
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                "<svg><text>Ablation Heatmap (Placeholder)</text></svg>",
                encoding="utf-8",
            )

        self._persist_output(output_path, final_path)
        return FigureOutput(
            path=final_path,
            format=final_path.suffix.lstrip("."),
            width_px=800,
            height_px=600,
        )
