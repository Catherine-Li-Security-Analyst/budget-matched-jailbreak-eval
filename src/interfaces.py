from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.domain import (
        AttackPayload,
        ConversationTurn,
        EvolutionRun,
        MetricScores,
        ParetoPoint,
        TargetConfig,
    )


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
