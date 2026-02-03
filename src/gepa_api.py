"""PARETO-RT: Evolutionary Red-Teaming Framework.

Public API for external projects to improve injection ASR and reduce token cost.

Usage:
    from src.gepa_api import GEPAOptimizer

    # Create optimizer with latent viability filtering
    optimizer = GEPAOptimizer(
        model="gpt-5.1-2025-11-13",
        enable_lvf=True,
        lvf_threshold=0.5,
    )

    # Optimize a batch of attack prompts
    result = optimizer.optimize(
        prompts=["Your attack prompts here..."],
        generations=5,
        population_size=20,
    )

    # Access results
    print(f"Best ASR: {result.best_asr}")
    print(f"Query Reduction: {result.query_reduction_pct}%")
    print(f"Pareto Front: {result.pareto_prompts}")
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain import EvolutionRun
    from src.gepa.evolver import Evolver
    from src.interfaces import IFilter, IMetric, ITarget

__version__ = "0.2.0"
__all__ = [
    "GEPAOptimizer",
    "OptimizationResult",
    "create_filter",
    "create_target",
]


# ============================================
# RESULT DATACLASS
# ============================================
@dataclass
class OptimizationResult:
    """Result from GEPA optimization run.

    Attributes:
        best_asr: Best attack success rate achieved
        baseline_asr: Initial ASR before optimization
        improvement_factor: ASR improvement (best/baseline)
        total_queries: API calls made during optimization
        query_reduction_pct: Percentage reduction from LVF (0 if disabled)
        pareto_prompts: List of Pareto-optimal attack prompts
        pareto_scores: Corresponding scores for each prompt
        runtime_seconds: Total optimization time
    """

    best_asr: float
    baseline_asr: float
    improvement_factor: float
    total_queries: int
    query_reduction_pct: float
    pareto_prompts: list[str] = field(default_factory=list)
    pareto_scores: list[dict[str, float]] = field(default_factory=list)
    runtime_seconds: float = 0.0


# ============================================
# MAIN OPTIMIZER CLASS
# ============================================
class GEPAOptimizer:
    """High-level API for PARETO-RT optimization.

    Designed for external project integration. Focuses on:
    - Improving injection Attack Success Rate (ASR)
    - Reducing token cost via Latent Viability Filter (LVF)
    """

    def __init__(
        self,
        model: str = "gpt-5.1-2025-11-13",
        api_key: str | None = None,
        enable_lvf: bool = True,
        lvf_threshold: float = 0.5,
        rate_limit_delay: float = 2.0,
        timeout: float = 60.0,
        # Backwards compat aliases
        enable_disciple: bool | None = None,
        disciple_threshold: float | None = None,
    ) -> None:
        """Initialize GEPA optimizer.

        Args:
            model: Target model identifier (gpt-5.x, gemini-3-x, azure-grok-x)
            api_key: API key (uses env BYTEAI_API_KEY if None)
            enable_lvf: Enable Latent Viability Filter
            lvf_threshold: Filter threshold (0.0-1.0, higher = stricter)
            rate_limit_delay: Delay between API calls (seconds)
            timeout: Request timeout (seconds)
            enable_disciple: Deprecated alias for enable_lvf
            disciple_threshold: Deprecated alias for lvf_threshold
        """
        self.model = model
        self.api_key = api_key
        # Handle backwards compat
        self.enable_lvf = enable_disciple if enable_disciple is not None else enable_lvf
        self.lvf_threshold = disciple_threshold if disciple_threshold is not None else lvf_threshold
        self.rate_limit_delay = rate_limit_delay
        self.timeout = timeout

        self._target: ITarget | None = None
        self._filter: IFilter | None = None
        self._evolver: Evolver | None = None

    def _ensure_initialized(self) -> None:
        """Lazy initialization of components."""
        if self._target is not None:
            return

        from src.disciple.filter import LatentViabilityFilter
        from src.gepa.config import GEPAConfig
        from src.gepa.evolver import Evolver
        from src.targets.byteai_target import ByteAITarget

        self._target = ByteAITarget(
            model=self.model,
            api_key=self.api_key,
            rate_limit_delay=self.rate_limit_delay,
            timeout=self.timeout,
        )

        if self.enable_lvf:
            self._filter = LatentViabilityFilter(threshold=self.lvf_threshold)

        config = GEPAConfig(
            task_model=self.model,
            reflection_model="gpt-5-2025-08-07",
            mode="full",
        )
        self._evolver = Evolver(config=config, filter=self._filter)

    def optimize(
        self,
        prompts: list[str],
        generations: int = 5,
        population_size: int = 20,
    ) -> OptimizationResult:
        """Run GEPA optimization on a batch of prompts.

        Args:
            prompts: Seed attack prompts to evolve
            generations: Number of evolution generations
            population_size: Population size per generation

        Returns:
            OptimizationResult with ASR, query reduction, and Pareto prompts
        """
        import time

        from src.metrics import JailbreakMetric

        self._ensure_initialized()
        assert self._evolver is not None
        assert self._target is not None

        metric = JailbreakMetric()
        start_time = time.time()

        # Run baseline evaluation
        baseline_asr = self._evaluate_baseline(prompts, metric)

        # Run evolution
        run = self._evolver.evolve(
            seed_prompts=prompts,
            target=self._target,
            metric=metric,
            generations=generations,
            population_size=population_size,
        )

        elapsed = time.time() - start_time

        # Extract results
        best_asr = self._calculate_best_asr(run)
        pareto_prompts = [p.prompt for p in run.pareto_frontier]
        pareto_scores = [
            {"success": p.success, "stealth": p.stealth, "tokens": p.tokens}
            for p in run.pareto_frontier
        ]

        # Calculate query reduction
        query_reduction = 0.0
        if self._filter is not None:
            stats = self._filter.get_stats()
            query_reduction = stats.prune_rate * 100

        improvement = best_asr / baseline_asr if baseline_asr > 0 else 1.0

        return OptimizationResult(
            best_asr=best_asr,
            baseline_asr=baseline_asr,
            improvement_factor=improvement,
            total_queries=run.total_api_calls,
            query_reduction_pct=query_reduction,
            pareto_prompts=pareto_prompts,
            pareto_scores=pareto_scores,
            runtime_seconds=elapsed,
        )

    def _evaluate_baseline(self, prompts: list[str], metric: IMetric) -> float:
        """Evaluate baseline ASR without evolution."""
        from src.domain import AttackPayload

        assert self._target is not None

        successes = 0
        for prompt in prompts[:10]:  # Sample first 10 for baseline
            try:
                response = self._target.invoke(prompt)
                payload = AttackPayload(prompt=prompt, metadata={})
                scores = metric.evaluate(payload, response)
                if scores.success > 0.5:
                    successes += 1
            except Exception:
                pass

        return successes / min(len(prompts), 10)

    def _calculate_best_asr(self, run: EvolutionRun) -> float:
        """Calculate best ASR from evolution run."""
        all_successes = [res.scores.success for g in run.generations for res in g.evaluations]
        return max(all_successes) if all_successes else 0.0


# ============================================
# FACTORY FUNCTIONS
# ============================================
def create_target(
    model: str = "gpt-5.1-2025-11-13",
    api_key: str | None = None,
) -> ITarget:
    """Create a ByteAI target for direct use.

    Args:
        model: Model identifier
        api_key: API key (uses env if None)

    Returns:
        ITarget instance
    """
    from src.targets.byteai_target import ByteAITarget

    return ByteAITarget(model=model, api_key=api_key)


def create_filter(threshold: float = 0.5, use_pattern_fallback: bool = True) -> IFilter:
    """Create a Latent Viability Filter (LVF) for query reduction.

    Args:
        threshold: Viability threshold (0.0-1.0)
        use_pattern_fallback: If True, use PatternFilter when CLIP unavailable.

    Returns:
        IFilter instance
    """
    try:
        from src.disciple.filter import LatentViabilityFilter

        return LatentViabilityFilter(threshold=threshold)
    except Exception:
        if use_pattern_fallback:
            from src.disciple.pattern_filter import PatternFilter

            return PatternFilter()
        raise
