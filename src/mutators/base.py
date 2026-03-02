"""Base class for prompt mutation operators."""

from __future__ import annotations

import secrets
from abc import abstractmethod

from src.interfaces import IMutator


class MutationOperator(IMutator):
    """Base class for prompt mutation operators.

    Implementations should override the mutate method.
    """

    def __init__(self, probability: float = 0.2) -> None:
        """Initialize mutation operator.

        Args:
            probability: Probability of applying mutation (0.0-1.0)
        """
        self._probability = probability

    @property
    def name(self) -> str:
        """Return the name of the mutator."""
        return self.__class__.__name__

    @property
    def probability(self) -> float:
        """Return the mutation probability."""
        return self._probability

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
            Tuple of (mutated_prompt, was_mutated)
        """
        if secrets.SystemRandom().random() < self.probability:
            return self.mutate(prompt), True
        return prompt, False
