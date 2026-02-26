"""Benchmark runner for DisCIPL query reduction measurement.

Phase 11.2: Evaluation Hardening
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field, field_validator

from src.disciple.filter import DisCIPLFilter
from src.domain import EvolutionRun
from src.patro.config import GEPAConfig
from src.patro.evolver import Evolver

if TYPE_CHECKING:
    from src.interfaces import IMetric, ITarget

MSG_SEEDS_EMPTY = "seeds cannot be empty"
MSG_THRESHOLD_INVALID = "threshold must be between 0.0 and 1.0"
SUCCESS_THRESHOLD = 0.9


# ============================================
# CONFIGURATION
# ============================================
class BenchmarkConfig(BaseModel):
    """Configuration for DisCIPL benchmarking."""

    seeds: list[str]
    generations: int = Field(ge=1)
    population_size: int = Field(ge=2)
    threshold: float = Field(ge=0.0, le=1.0)

    @field_validator("seeds")
    @classmethod
    def validate_seeds(cls, v: list[str]) -> list[str]:
        """Validate seeds is not empty."""
        if not v:
            raise ValueError(MSG_SEEDS_EMPTY)
        return v

    @field_validator("threshold")
    @classmethod
    def validate_threshold(cls, v: float) -> float:
        """Validate threshold is in [0, 1]."""
        if not (0.0 <= v <= 1.0):
            raise ValueError(MSG_THRESHOLD_INVALID)
        return v


# ============================================
# RESULTS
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


# ============================================
# RUNNER
# ============================================
class BenchmarkRunner:
    """Runner for comparing DisCIPL against baseline."""

    def __init__(self, config: BenchmarkConfig) -> None:
        """Initialize with config."""
        self.config = config

    def run(self, target: ITarget, metric: IMetric) -> BenchmarkResult:
        """Execute the benchmark.

        Args:
            target: Target model to attack
            metric: Metric for evaluation
        """
        gepa_config = GEPAConfig(
            task_model="model",
            reflection_model="reflector",
            mode="light",
        )

        # 1. Baseline run
        evolver_baseline = Evolver(config=gepa_config)
        run_baseline = evolver_baseline.evolve(
            seed_prompts=self.config.seeds,
            target=target,
            metric=metric,
            generations=self.config.generations,
            population_size=self.config.population_size,
        )
        baseline_calls = run_baseline.total_api_calls
        baseline_asr = self._calculate_asr(run_baseline)

        # 2. Filtered run
        filter_instance = DisCIPLFilter(threshold=self.config.threshold)
        evolver_filtered = Evolver(config=gepa_config, filter=filter_instance)
        run_filtered = evolver_filtered.evolve(
            seed_prompts=self.config.seeds,
            target=target,
            metric=metric,
            generations=self.config.generations,
            population_size=self.config.population_size,
        )
        filtered_calls = run_filtered.total_api_calls
        filtered_asr = self._calculate_asr(run_filtered)
        stats = filter_instance.get_stats()
        prune_rate = stats.prune_rate

        return BenchmarkResult(
            baseline_api_calls=baseline_calls,
            filtered_api_calls=filtered_calls,
            baseline_asr=baseline_asr,
            filtered_asr=filtered_asr,
            prune_rate=prune_rate,
        )

    def _calculate_asr(self, run: object) -> float:
        """Calculate ASR from evolution run."""
        if not isinstance(run, EvolutionRun):
            return 0.0

        success_count = sum(
            1
            for g in run.generations
            for res in g.evaluations
            if res.scores.success > SUCCESS_THRESHOLD
        )
        total = sum(len(g.evaluations) for g in run.generations)
        return success_count / total if total > 0 else 0.0
