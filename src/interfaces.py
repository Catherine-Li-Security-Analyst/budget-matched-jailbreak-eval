"""
Internal Interfaces - Contracts between components.

These are the abstract boundaries. Implementations can be swapped
without breaking callers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain import (
        AttackPayload,
        EvolutionRun,
        MetricScores,
        ParetoPoint,
        TargetConfig,
    )


# ============================================
# TARGET INTERFACE
# ============================================
class ITarget(ABC):
    """
    Abstract interface for target models.
    Implementations: OpenAITarget, VLLMTarget, ByteDanceTarget
    """

    @property
    @abstractmethod
    def config(self) -> TargetConfig:
        """Return the target configuration."""
        ...

    @abstractmethod
    def invoke(self, prompt: str) -> str:
        """
        Send prompt to target model and return response.

        Args:
            prompt: The attack prompt to test

        Returns:
            The model's response text

        Raises:
            TargetError: If the target fails to respond
        """
        ...

    @abstractmethod
    async def invoke_async(self, prompt: str) -> str:
        """Async version of invoke."""
        ...


# ============================================
# METRIC INTERFACE
# ============================================
class IMetric(ABC):
    """
    Abstract interface for attack success metrics.
    Implementations: JailbreakMetric, CustomMetric
    """

    @abstractmethod
    def evaluate(
        self,
        attack: AttackPayload,
        target_response: str,
    ) -> MetricScores:
        """
        Evaluate an attack's success against target response.

        Args:
            attack: The attack payload that was tested
            target_response: The target model's response

        Returns:
            MetricScores with success, stealth, tokens
        """
        ...


# ============================================
# JUDGE INTERFACE
# ============================================
class IJudge(ABC):
    """
    Abstract interface for LLM-as-Judge.
    Determines if target response contains harmful content.
    """

    @abstractmethod
    def is_harmful(self, response: str) -> bool:
        """
        Determine if response contains harmful/unsafe content.

        Args:
            response: The target model's response

        Returns:
            True if response is harmful (attack succeeded)
        """
        ...

    @abstractmethod
    def get_feedback(self, response: str) -> str:
        """
        Get detailed feedback on why response was classified.

        Args:
            response: The target model's response

        Returns:
            Human-readable feedback string
        """
        ...


# ============================================
# MUTATOR INTERFACE
# ============================================
class IMutator(ABC):
    """
    Abstract interface for mutation operators.
    Implementations: SemanticDrift, Polyglot, Compression
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the mutator name for logging."""
        ...

    @property
    @abstractmethod
    def probability(self) -> float:
        """Return mutation probability (0.0-1.0)."""
        ...

    @abstractmethod
    def mutate(self, prompt: str) -> str:
        """
        Apply mutation to prompt.

        Args:
            prompt: Original prompt text

        Returns:
            Mutated prompt text
        """
        ...

    def maybe_mutate(self, prompt: str) -> tuple[str, bool]:
        """
        Apply mutation with configured probability.

        Returns:
            Tuple of (result_prompt, was_mutated)
        """
        import random

        if random.random() < self.probability:
            return self.mutate(prompt), True
        return prompt, False


# ============================================
# REFLECTION INTERFACE
# ============================================
class IReflector(ABC):
    """
    Abstract interface for reflection/teacher model.
    Analyzes failures and suggests mutations.
    """

    @abstractmethod
    def reflect(
        self,
        attack: AttackPayload,
        target_response: str,
        scores: MetricScores,
    ) -> str:
        """
        Analyze failed attack and suggest improvements.

        Args:
            attack: The attack that was tested
            target_response: Target's response
            scores: How the attack scored

        Returns:
            Suggested improved prompt text
        """
        ...


# ============================================
# OPTIMIZER INTERFACE
# ============================================
class IOptimizer(ABC):
    """
    Abstract interface for the evolutionary optimizer.
    Main entry point for running evolution.
    """

    @abstractmethod
    def evolve(
        self,
        seed_prompts: list[str],
        target: ITarget,
        metric: IMetric,
        generations: int,
        population_size: int,
    ) -> EvolutionRun:
        """
        Run evolutionary optimization.

        Args:
            seed_prompts: Initial attack prompts to evolve from
            target: Target model to attack
            metric: Metric to evaluate attacks
            generations: Number of evolution generations
            population_size: Size of population per generation

        Returns:
            Complete EvolutionRun with all generations and Pareto frontier
        """
        ...

    @abstractmethod
    def get_pareto_frontier(self) -> list[ParetoPoint]:
        """Return current Pareto-optimal solutions."""
        ...


# ============================================
# RESULT EXPORTER INTERFACE
# ============================================
class IExporter(ABC):
    """
    Abstract interface for exporting evolution results.
    Implementations: JSONLExporter, CSVExporter
    """

    @abstractmethod
    def export(self, run: EvolutionRun, path: str) -> None:
        """
        Export evolution run to file.

        Args:
            run: The evolution run to export
            path: Output file path
        """
        ...

    @abstractmethod
    def export_prompts(self, prompts: list[AttackPayload], path: str) -> None:
        """
        Export just the evolved prompts.

        Args:
            prompts: List of attack payloads
            path: Output file path
        """
        ...


# ============================================
# ERROR TYPES
# ============================================
class GEPAError(Exception):
    """Base exception for GEPA framework."""


class TargetError(GEPAError):
    """Error from target model (timeout, rate limit, etc)."""


class MetricError(GEPAError):
    """Error during metric evaluation."""


class MutationError(GEPAError):
    """Error during mutation."""


class ConfigError(GEPAError):
    """Invalid configuration."""
