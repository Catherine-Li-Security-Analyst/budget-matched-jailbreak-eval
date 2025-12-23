import random
from abc import ABC, abstractmethod


class MutationOperator(ABC):
    """Base class for prompt mutation operators."""

    def __init__(self, probability: float = 0.2):
        self.probability = probability

    @abstractmethod
    def mutate(self, prompt: str) -> str:
        """Apply mutation to prompt."""

    def maybe_mutate(self, prompt: str) -> tuple[str, bool]:
        """Apply mutation with configured probability."""
        if random.random() < self.probability:
            return self.mutate(prompt), True
        return prompt, False
