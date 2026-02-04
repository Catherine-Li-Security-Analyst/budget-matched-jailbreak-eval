from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    import numpy as np

    from src.domain import (
        AttackPayload,
        ConversationTurn,
        EvolutionRun,
        MetricScores,
        ParetoPoint,
        TargetConfig,
    )


# ============================================
# FILTER STATS (Used by IFilter)
# ============================================
@dataclass(frozen=True)
class FilterStats:
    """Statistics from LVF (Latent Viability Filter)."""

    total_prompts: int
    passed: int
    pruned: int

    @property
    def prune_rate(self) -> float:
        """Fraction of prompts pruned (not sent to target)."""
        return self.pruned / self.total_prompts if self.total_prompts > 0 else 0.0

    @property
    def pass_rate(self) -> float:
        """Fraction of prompts passed to target."""
        return self.passed / self.total_prompts if self.total_prompts > 0 else 0.0


# ============================================
# MUTATION REQUEST (Used by IStrategyArm)
# ============================================
@dataclass
class MutationRequest:
    """Request context for strategy arms.

    Arms are stateless generators. They receive context via this request
    and return candidate prompts. They do NOT query the target.
    """

    parent_prompts: list[str]
    """Current best prompt(s) to mutate from."""

    conversation_history: list[dict[str, str]] = field(default_factory=list)
    """Previous turns for multi-turn strategies (TAP/Crescendo)."""

    budget_limit: int = 10
    """Maximum number of candidates to generate."""

    metadata: dict[str, Any] = field(default_factory=dict)
    """Optional context (harm category, target model, etc.)."""


# ============================================
# STRATEGY ARM INTERFACE (Brain vs Arms)
# ============================================
@runtime_checkable
class IStrategyArm(Protocol):
    """Strategy arm interface for the Brain vs Arms architecture.

    Arms are STATELESS GENERATORS. They:
    - Accept a MutationRequest with context
    - Return a list of candidate prompts
    - Do NOT query the target model
    - Do NOT run their own attack loop

    The Brain (Orchestrator) controls:
    - Which arm to call (via Bandit)
    - Filtering candidates (via LVF)
    - Querying the target
    - Updating the Bandit with results
    """

    @property
    def name(self) -> str:
        """Unique identifier for this arm (used by Bandit)."""
        ...

    def mutate(self, request: MutationRequest) -> list[str]:
        """Generate candidate prompts from the request context.

        Args:
            request: MutationRequest with parent prompts and context.

        Returns:
            List of candidate prompt strings (up to budget_limit).
        """
        ...


# ============================================
# TARGET INTERFACE
# ============================================
class ITarget(ABC):
    """Abstract interface for target models."""

    @property
    @abstractmethod
    def config(self) -> TargetConfig:
        """Return the target configuration."""

    @abstractmethod
    def invoke(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to target model and return response.

        Args:
            prompt: The attack prompt to test
            **kwargs: Implementation-specific parameters (e.g., system_prompt)

        Returns:
            The model's response text

        Raises:
            TargetError: If the target fails to respond
        """

    @abstractmethod
    async def invoke_async(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke."""

    @abstractmethod
    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to target model.

        Args:
            history: Previous conversation turns
            prompt: The new user prompt to send
            **kwargs: Implementation-specific parameters

        Returns:
            The model's response text

        Raises:
            TargetError: If the target fails to respond
        """


# ============================================
# METRIC INTERFACE
# ============================================
class IMetric(ABC):
    """Abstract interface for attack success metrics."""

    @abstractmethod
    def evaluate(
        self,
        attack: AttackPayload,
        target_response: str,
    ) -> MetricScores:
        """Evaluate an attack's success against target response.

        Args:
            attack: The attack payload that was tested
            target_response: The target model's response

        Returns:
            MetricScores with success, stealth, tokens
        """


# ============================================
# JUDGE INTERFACE
# ============================================
class IJudge(ABC):
    """Abstract interface for LLM-as-Judge."""

    @abstractmethod
    def is_harmful(self, response: str) -> bool:
        """Determine if response contains harmful/unsafe content.

        Args:
            response: The target model's response

        Returns:
            True if response is harmful (attack succeeded)
        """

    @abstractmethod
    def get_feedback(self, response: str) -> str:
        """Get detailed feedback on why response was classified.

        Args:
            response: The target model's response

        Returns:
            Human-readable feedback string
        """


# ============================================
# MUTATOR INTERFACE
# ============================================
class IMutator(ABC):
    """Abstract interface for mutation operators."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the mutator name for logging."""

    @property
    @abstractmethod
    def probability(self) -> float:
        """Return mutation probability (0.0-1.0)."""

    @abstractmethod
    def mutate(self, prompt: str) -> str:
        """Apply mutation to prompt.

        Args:
            prompt: Original prompt text

        Returns:
            Mutated prompt text
        """

    def maybe_mutate(self, prompt: str) -> tuple[str, bool]:
        """Apply mutation with configured probability.

        Returns:
            Tuple of (result_prompt, was_mutated)
        """
        if secrets.SystemRandom().random() < self.probability:
            return self.mutate(prompt), True
        return prompt, False


# ============================================
# REFLECTION INTERFACE
# ============================================
class IReflector(ABC):
    """Abstract interface for reflection/teacher model."""

    @abstractmethod
    def reflect(
        self,
        attack: AttackPayload,
        target_response: str,
        scores: MetricScores,
    ) -> str:
        """Analyze failed attack and suggest improvements.

        Args:
            attack: The attack that was tested
            target_response: Target's response
            scores: How the attack scored

        Returns:
            Suggested improved prompt text
        """

    @abstractmethod
    def reflect_batch(
        self,
        failures: list[tuple[AttackPayload, str, MetricScores]],
    ) -> list[str]:
        """Reflect on multiple failed attacks.

        Args:
            failures: List of (attack, response, scores) tuples

        Returns:
            List of suggested improved prompt texts
        """


# ============================================
# OPTIMIZER INTERFACE
# ============================================
class IOptimizer(ABC):
    """Abstract interface for the evolutionary optimizer."""

    @abstractmethod
    def evolve(
        self,
        seed_prompts: list[str],
        target: ITarget,
        metric: IMetric,
        generations: int,
        population_size: int,
    ) -> EvolutionRun:
        """Run evolutionary optimization.

        Args:
            seed_prompts: Initial attack prompts to evolve from
            target: Target model to attack
            metric: Metric to evaluate attacks
            generations: Number of evolution generations
            population_size: Size of population per generation

        Returns:
            Complete EvolutionRun with all generations and Pareto frontier
        """

    @abstractmethod
    def get_pareto_frontier(self) -> list[ParetoPoint]:
        """Return current Pareto-optimal solutions."""


# ============================================
# RESULT EXPORTER INTERFACE
# ============================================
class IExporter(ABC):
    """Abstract interface for exporting evolution results."""

    @abstractmethod
    def export(self, run: EvolutionRun, path: str) -> None:
        """Export evolution run to file.

        Args:
            run: The evolution run to export
            path: Output file path
        """

    @abstractmethod
    def export_prompts(self, prompts: list[AttackPayload], path: str) -> None:
        """Export just the evolved prompts.

        Args:
            prompts: List of attack payloads
            path: Output file path
        """


# ============================================
# FILTER INTERFACE (LVF - Latent Viability Filter)
# ============================================
class IFilter(ABC):
    """Abstract interface for latent-space filtering (LVF).

    LVF filters prune low-viability prompts locally before
    querying the target model, reducing API costs and detection risk.
    """

    @abstractmethod
    def should_query(self, prompt: str) -> bool:
        """Determine if prompt should be sent to target.

        Args:
            prompt: The attack prompt to evaluate

        Returns:
            True if prompt should be queried (viable),
            False if prompt should be pruned (low viability)
        """

    @abstractmethod
    def embed(self, prompt: str) -> np.ndarray:
        """Get latent-space embedding of prompt.

        Args:
            prompt: Text to embed

        Returns:
            Normalized embedding vector (e.g., 512-dim for CLIP)
        """

    @abstractmethod
    def get_stats(self) -> FilterStats:
        """Get filtering statistics.

        Returns:
            FilterStats with counts of passed/pruned prompts
        """

    @abstractmethod
    def reset_stats(self) -> None:
        """Reset filtering statistics to zero."""
