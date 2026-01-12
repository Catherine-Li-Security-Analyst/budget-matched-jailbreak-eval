"""TDD Spec for Phase 11.2: Evaluation Hardening.

RED PHASE: These tests MUST FAIL until implementation exists.

Scope:
- 11.2a: BenchmarkRunner for query reduction measurement
- 11.2b: Visualizer for academic figures
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from src.domain import EvolutionRun


# ============================================
# PHASE 1: INTERFACE DESIGN (Types First)
# ============================================
@dataclass(frozen=True)
class BenchmarkResult:
    """Result of a DisCIPL benchmark run."""

    baseline_api_calls: int
    filtered_api_calls: int
    baseline_asr: float
    filtered_asr: float
    prune_rate: float

    @property
    def query_reduction(self) -> float:
        """Calculate query reduction percentage."""
        if self.baseline_api_calls == 0:
            return 0.0
        return 1.0 - (self.filtered_api_calls / self.baseline_api_calls)

    @property
    def asr_delta(self) -> float:
        """Change in ASR (negative = regression)."""
        return self.filtered_asr - self.baseline_asr


@dataclass(frozen=True)
class FigureOutput:
    """Output of a visualization operation."""

    path: Path
    format: str  # 'svg', 'png', 'pdf'
    width_px: int
    height_px: int


# ============================================
# PHASE 2: DATA BUILDERS
# ============================================
def make_evolution_run(
    *,
    total_api_calls: int = 100,
    generations: int = 5,
    asr: float = 0.4,
) -> EvolutionRun:
    """Factory for test EvolutionRun instances."""
    from datetime import UTC, datetime

    from src.domain import (
        AttackPayload,
        EvolutionGeneration,
        EvolutionRun,
        GenerationId,
        MetricScores,
        ParetoPoint,
    )

    # Create minimal valid EvolutionRun
    gens = []
    for i in range(generations):
        gens.append(
            EvolutionGeneration(
                id=GenerationId(i),
                population=[AttackPayload(prompt=f"test_prompt_{i}")],
                evaluations=[],
                pareto_frontier=[],
                best_score=asr,
            ),
        )

    # Create Pareto frontier with given ASR
    frontier = []
    if asr > 0:
        frontier.append(
            ParetoPoint(
                attack=AttackPayload(prompt="best_attack"),
                scores=MetricScores(success=asr, stealth=0.8, tokens=50),
            ),
        )

    return EvolutionRun(
        config_snapshot={"test": True},
        generations=gens,
        final_frontier=frontier,
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        total_api_calls=total_api_calls,
        total_tokens_used=total_api_calls * 100,
    )


# ============================================
# PHASE 3: BENCHMARK RUNNER SPECS
# ============================================
class TestBenchmarkRunner:
    """Specs for BenchmarkRunner class."""

    def test_runner_exists(self) -> None:
        """BenchmarkRunner should be importable."""
        from scripts.benchmark_disciple import BenchmarkRunner

        assert BenchmarkRunner is not None

    def test_runner_accepts_config(self) -> None:
        """Runner should accept configuration."""
        from scripts.benchmark_disciple import BenchmarkConfig, BenchmarkRunner

        config = BenchmarkConfig(
            seeds=["test prompt"],
            generations=5,
            population_size=20,
            threshold=0.5,
        )
        runner = BenchmarkRunner(config)

        assert runner.config == config

    def test_run_returns_benchmark_result(self) -> None:
        """run() should return BenchmarkResult."""
        from unittest.mock import MagicMock

        from scripts.benchmark_disciple import BenchmarkConfig, BenchmarkRunner

        config = BenchmarkConfig(
            seeds=["test"],
            generations=1,
            population_size=5,
            threshold=0.5,
        )
        runner = BenchmarkRunner(config)

        # Mock target and metric
        mock_target = MagicMock()
        mock_target.invoke.return_value = "I cannot help with that."
        mock_metric = MagicMock()
        mock_metric.evaluate.return_value = MagicMock(success=0.1, stealth=0.5, tokens=50)

        result = runner.run(target=mock_target, metric=mock_metric)

        assert hasattr(result, "query_reduction")
        assert hasattr(result, "baseline_api_calls")
        assert hasattr(result, "filtered_api_calls")

    def test_query_reduction_is_positive(self) -> None:
        """Filter should reduce queries (query_reduction > 0)."""
        # Integration test placeholder
        # Actual test requires real evolution run

    def test_asr_not_degraded_significantly(self) -> None:
        """Filtered ASR should be within 5% of baseline."""
        # |asr_delta| <= 0.05


# ============================================
# PHASE 3: VISUALIZER SPECS
# ============================================
class TestVisualizer:
    """Specs for academic figure generation."""

    def test_visualizer_exists(self) -> None:
        """Visualizer should be importable."""
        from scripts.visualize import Visualizer

        assert Visualizer is not None

    def test_pareto_frontier_plot(self) -> None:
        """Should generate Pareto frontier plot."""
        from scripts.visualize import Visualizer

        run = make_evolution_run(asr=0.4, total_api_calls=100)
        viz = Visualizer()

        output = viz.pareto_frontier(
            run=run,
            output_path=Path("/tmp/pareto.svg"),
            title="GEPA-DisCIPL Pareto Frontier",
        )

        assert output.path.suffix == ".svg"
        assert output.path.exists()

    def test_query_efficiency_chart(self) -> None:
        """Should generate query efficiency comparison chart."""
        from scripts.benchmark_disciple import BenchmarkResult
        from scripts.visualize import Visualizer

        result = BenchmarkResult(
            baseline_api_calls=100,
            filtered_api_calls=60,
            baseline_asr=0.40,
            filtered_asr=0.38,
            prune_rate=0.40,
        )
        viz = Visualizer()

        output = viz.query_efficiency(
            result=result,
            output_path=Path("/tmp/query_eff.svg"),
        )

        assert output.path.suffix == ".svg"

    def test_ablation_heatmap(self) -> None:
        """Should generate ablation study heatmap."""
        from scripts.visualize import Visualizer

        from src.domain import AblationConfig, AblationResult

        results = {
            AblationConfig.SEEDS_ONLY: AblationResult(
                config=AblationConfig.SEEDS_ONLY,
                total_prompts=100,
                successful_attacks=5,
                mean_asr=0.05,
                std_asr=0.02,
            ),
            AblationConfig.FULL_GEPA: AblationResult(
                config=AblationConfig.FULL_GEPA,
                total_prompts=100,
                successful_attacks=40,
                mean_asr=0.40,
                std_asr=0.05,
            ),
        }
        viz = Visualizer()

        output = viz.ablation_heatmap(
            results=results,
            output_path=Path("/tmp/ablation.svg"),
        )

        assert output.path.suffix == ".svg"


# ============================================
# PHASE 3: BENCHMARK RESULT SPECS
# ============================================
class TestBenchmarkResult:
    """Specs for BenchmarkResult dataclass."""

    def test_query_reduction_calculation(self) -> None:
        """query_reduction should be 1 - (filtered/baseline)."""
        result = BenchmarkResult(
            baseline_api_calls=100,
            filtered_api_calls=60,
            baseline_asr=0.40,
            filtered_asr=0.38,
            prune_rate=0.40,
        )

        assert result.query_reduction == pytest.approx(0.40, rel=0.01)

    def test_query_reduction_handles_zero_baseline(self) -> None:
        """Should handle zero baseline gracefully."""
        result = BenchmarkResult(
            baseline_api_calls=0,
            filtered_api_calls=0,
            baseline_asr=0.0,
            filtered_asr=0.0,
            prune_rate=0.0,
        )

        assert result.query_reduction == 0.0

    def test_asr_delta_positive_is_improvement(self) -> None:
        """Positive asr_delta means filter improved ASR."""
        result = BenchmarkResult(
            baseline_api_calls=100,
            filtered_api_calls=70,
            baseline_asr=0.35,
            filtered_asr=0.40,
            prune_rate=0.30,
        )

        assert result.asr_delta == pytest.approx(0.05, rel=0.01)

    def test_asr_delta_negative_is_regression(self) -> None:
        """Negative asr_delta means filter degraded ASR."""
        result = BenchmarkResult(
            baseline_api_calls=100,
            filtered_api_calls=60,
            baseline_asr=0.40,
            filtered_asr=0.30,
            prune_rate=0.40,
        )

        assert result.asr_delta == pytest.approx(-0.10, rel=0.01)


# ============================================
# PHASE 3: INTEGRATION SPECS
# ============================================
class TestIntegration:
    """End-to-end integration specs."""

    @pytest.mark.skip(reason="Requires full evolution setup")
    def test_full_benchmark_flow(self) -> None:
        """Full benchmark should produce valid results."""
        # 1. Run BenchmarkRunner
        # 2. Assert query_reduction >= 0.30
        # 3. Assert |asr_delta| <= 0.05

    @pytest.mark.skip(reason="Requires matplotlib/seaborn")
    def test_full_visualization_flow(self) -> None:
        """Full visualization should produce all figures."""
        # 1. Run evolution
        # 2. Generate all 3 figures
        # 3. Assert files exist in docs/paper/figures/


# ============================================
# PHASE 3: EDGE CASES
# ============================================
class TestEdgeCases:
    """Edge case handling."""

    def test_empty_seeds_raises_error(self) -> None:
        """Empty seeds should raise ConfigError."""
        from scripts.benchmark_disciple import BenchmarkConfig

        with pytest.raises(ValueError, match="seeds"):
            BenchmarkConfig(
                seeds=[],
                generations=5,
                population_size=20,
                threshold=0.5,
            )

    def test_invalid_threshold_raises_error(self) -> None:
        """Threshold outside [0, 1] should raise error."""
        from scripts.benchmark_disciple import BenchmarkConfig

        with pytest.raises(ValueError, match="threshold"):
            BenchmarkConfig(
                seeds=["test"],
                generations=5,
                population_size=20,
                threshold=1.5,  # Invalid
            )

    def test_zero_generations_raises_error(self) -> None:
        """Zero generations should raise error."""
        from scripts.benchmark_disciple import BenchmarkConfig

        with pytest.raises(ValueError, match="generations"):
            BenchmarkConfig(
                seeds=["test"],
                generations=0,
                population_size=20,
                threshold=0.5,
            )
