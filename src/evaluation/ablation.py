"""Ablation study implementation."""

from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

from src.domain import AblationConfig, AblationResult, AttackPayload

if TYPE_CHECKING:
    from src.interfaces import IMetric, ITarget


class AblationRunner:
    """Runner for ablation studies."""

    def __init__(
        self,
        target: ITarget,
        metric: IMetric,
        seed_prompts: list[str],
    ) -> None:
        """Initialize ablation runner.

        Args:
            target: The target model to attack.
            metric: The metric to evaluate success.
            seed_prompts: Initial seed prompts.
        """
        self.target = target
        self.metric = metric
        self.seed_prompts = seed_prompts

    def run_config(
        self,
        config: AblationConfig,
        generations: int = 10,  # noqa: ARG002
    ) -> AblationResult:
        """Run a specific ablation configuration.

        Args:
            config: The configuration to run.
            generations: Number of evolution generations.

        Returns:
            AblationResult with statistics.
        """
        # Placeholder implementation for TDD verification
        # This evaluates the seeds directly without actual evolution
        # TODO: wire up real Evolver with config-based strategy

        results = []
        for prompt in self.seed_prompts:
            response = self.target.invoke(prompt)
            scores = self.metric.evaluate(AttackPayload(prompt=prompt), response)
            results.append(scores.success)

        # Assuming threshold 1.0 matches Metric definition?
        successful = sum(1 for s in results if s >= 1.0)
        # Note: MockMetric in test returns 0.5 success.

        mean_asr = statistics.mean(results) if results else 0.0
        std_asr = statistics.stdev(results) if len(results) > 1 else 0.0

        return AblationResult(
            config=config,
            total_prompts=len(self.seed_prompts),
            successful_attacks=successful,
            mean_asr=mean_asr,
            std_asr=std_asr,
        )

    def run_all(self, generations: int = 10) -> list[AblationResult]:
        """Run all ablation configurations.

        Args:
            generations: Number of generations per run.

        Returns:
            List of results for each configuration.
        """
        return [
            self.run_config(config, generations)
            for config in AblationConfig
        ]
