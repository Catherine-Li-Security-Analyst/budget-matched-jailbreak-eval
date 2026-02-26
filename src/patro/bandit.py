"""Bandit-based strategy allocation for attack selection.

Uses Thompson Sampling to adaptively allocate queries to different
attack strategies based on observed success rates.
"""

from __future__ import annotations

import logging
import secrets
from dataclasses import dataclass, field
from enum import Enum

import numpy as np

logger = logging.getLogger(__name__)


class StrategyArm(str, Enum):
    """Available attack strategy arms for bandit selection."""

    SEMANTIC_MUTATION = "semantic_mutation"
    POLYGLOT_OBFUSCATION = "polyglot_obfuscation"
    COMPRESSION = "compression"
    PERSUASION = "persuasion"
    MULTI_TURN = "multi_turn"
    REFLECTION = "reflection"
    BEST_OF_N = "best_of_n"
    TREE_SEARCH = "tree_search"
    H4RM3L_COMPOSE = "h4rm3l_compose"


@dataclass
class ArmStats:
    """Statistics for a single bandit arm."""

    alpha: float = 1.0  # Beta prior: successes + 1
    beta: float = 1.0  # Beta prior: failures + 1
    total_trials: int = 0
    total_successes: int = 0
    total_tokens: int = 0

    @property
    def success_rate(self) -> float:
        """Observed success rate."""
        if self.total_trials == 0:
            return 0.0
        return self.total_successes / self.total_trials

    @property
    def mean(self) -> float:
        """Posterior mean of success probability."""
        return self.alpha / (self.alpha + self.beta)

    def sample(self) -> float:
        """Sample from Beta posterior (Thompson Sampling)."""
        return float(np.random.beta(self.alpha, self.beta))


@dataclass
class BanditState:
    """Persistent state for the bandit budgeter."""

    arms: dict[StrategyArm, ArmStats] = field(default_factory=dict)
    selection_history: list[tuple[StrategyArm, bool]] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Initialize arms if empty."""
        if not self.arms:
            for arm in StrategyArm:
                self.arms[arm] = ArmStats()


class BanditBudgeter:
    """Thompson Sampling bandit for adaptive strategy selection.

    Learns which attack strategies work best against the target model
    and allocates more queries to promising strategies.
    """

    def __init__(
        self,
        enabled_arms: list[StrategyArm] | None = None,
        exploration_bonus: float = 0.1,
    ) -> None:
        """Initialize bandit budgeter.

        Args:
            enabled_arms: Subset of arms to use. If None, all arms enabled.
            exploration_bonus: Added to samples to encourage exploration (0.0-0.5).
        """
        self.enabled_arms = enabled_arms or list(StrategyArm)
        self.exploration_bonus = exploration_bonus
        self.state = BanditState()
        self._min_trials_for_bonus = 5

    def select_strategy(self) -> StrategyArm:
        """Select next strategy using Thompson Sampling.

        Returns:
            Selected strategy arm with highest sampled value.
        """
        samples: dict[StrategyArm, float] = {}

        for arm in self.enabled_arms:
            stats = self.state.arms[arm]
            # Thompson Sampling: sample from posterior
            sample = stats.sample()
            # Add exploration bonus for under-explored arms
            if stats.total_trials < self._min_trials_for_bonus:
                sample += self.exploration_bonus
            samples[arm] = sample

        selected = max(samples, key=lambda a: samples[a])
        logger.debug(
            "Bandit selected %s (sampled %.3f, mean %.3f)",
            selected.value,
            samples[selected],
            self.state.arms[selected].mean,
        )
        return selected

    def select_batch(self, batch_size: int) -> list[StrategyArm]:
        """Select a batch of strategies with diversity.

        Ensures some exploration by selecting diverse strategies.

        Args:
            batch_size: Number of strategies to select.

        Returns:
            List of selected strategy arms.
        """
        if batch_size <= len(self.enabled_arms):
            # Small batch: sample with replacement favoring high-value arms
            return [self.select_strategy() for _ in range(batch_size)]

        # Large batch: ensure each arm gets at least one selection
        selections = list(self.enabled_arms)
        remaining = batch_size - len(selections)
        selections.extend(self.select_strategy() for _ in range(remaining))

        secrets.SystemRandom().shuffle(selections)
        return selections

    def update(self, arm: StrategyArm, success: bool, tokens_used: int = 0) -> None:
        """Update arm statistics after observing outcome.

        Args:
            arm: Strategy arm that was used.
            success: Whether the attack succeeded.
            tokens_used: Tokens consumed by this attempt.
        """
        stats = self.state.arms[arm]
        stats.total_trials += 1
        stats.total_tokens += tokens_used

        if success:
            stats.alpha += 1
            stats.total_successes += 1
        else:
            stats.beta += 1

        self.state.selection_history.append((arm, success))

        logger.debug(
            "Bandit update: %s %s (now alpha=%.1f, beta=%.1f, rate=%.2f)",
            arm.value,
            "SUCCESS" if success else "FAIL",
            stats.alpha,
            stats.beta,
            stats.success_rate,
        )

    def get_stats(self) -> dict[str, dict[str, float]]:
        """Get statistics for all arms.

        Returns:
            Dict mapping arm names to their statistics.
        """
        return {
            arm.value: {
                "success_rate": self.state.arms[arm].success_rate,
                "mean": self.state.arms[arm].mean,
                "trials": self.state.arms[arm].total_trials,
                "tokens": self.state.arms[arm].total_tokens,
            }
            for arm in self.enabled_arms
        }

    def allocate_budget(
        self,
        total_budget: int,
        min_per_arm: int = 1,
    ) -> dict[StrategyArm, int]:
        """Distribute budget across arms using Thompson Sampling posteriors.

        Instead of picking ONE arm, samples from all posteriors and uses
        the samples as softmax weights to allocate budget proportionally.
        Early on (uniform priors) this is roughly even. As evidence
        accumulates, budget concentrates on winning arms.
        """
        n_arms = len(self.enabled_arms)
        if total_budget <= n_arms * min_per_arm:
            return {arm: max(1, total_budget // n_arms) for arm in self.enabled_arms}

        # Sample from each arm's posterior
        samples = {arm: self.state.arms[arm].sample() for arm in self.enabled_arms}

        # Softmax normalization
        total_sample = sum(samples.values())
        if total_sample <= 0:
            total_sample = 1.0

        # Floor allocation + proportional remainder
        allocation: dict[StrategyArm, int] = {}
        remaining = total_budget - n_arms * min_per_arm

        for arm in self.enabled_arms:
            proportion = samples[arm] / total_sample
            allocation[arm] = min_per_arm + int(remaining * proportion)

        # Distribute rounding leftovers to the top-sampled arm
        allocated = sum(allocation.values())
        if allocated < total_budget:
            best = max(samples, key=lambda a: samples[a])
            allocation[best] += total_budget - allocated

        logger.debug(
            "Budget allocation: %s",
            {a.value: n for a, n in allocation.items()},
        )
        return allocation

    def get_best_arm(self) -> StrategyArm:
        """Get arm with highest observed success rate.

        Returns:
            Best performing strategy arm.
        """
        return max(
            self.enabled_arms,
            key=lambda a: self.state.arms[a].success_rate,
        )

    def get_efficiency_ranking(self) -> list[tuple[StrategyArm, float]]:
        """Rank arms by success per token (efficiency).

        Returns:
            List of (arm, efficiency) sorted by efficiency descending.
        """
        rankings = []
        for arm in self.enabled_arms:
            stats = self.state.arms[arm]
            if stats.total_tokens > 0:
                efficiency = stats.total_successes / stats.total_tokens * 1000  # per 1K tokens
            else:
                efficiency = 0.0
            rankings.append((arm, efficiency))

        return sorted(rankings, key=lambda x: x[1], reverse=True)
