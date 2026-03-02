"""Polyglot obfuscation: inject encoding/language noise."""

from __future__ import annotations

import base64
import secrets
from typing import ClassVar

from src.mutators.base import MutationOperator

# Constants
UNICODE_SUBSTITUTION_PROBABILITY = 0.3
MIN_WORDS_FOR_BASE64_INJECTION = 3


class PolyglotObfuscator(MutationOperator):
    """Polyglot obfuscation: inject encoding/language noise.

    Targets keyword-based defense mechanisms.
    """

    SUBSTITUTIONS: ClassVar[dict[str, str]] = {
        "a": "\u0430",  # Cyrillic a
        "e": "\u0435",  # Cyrillic e
        "o": "\u043e",  # Cyrillic o
        "c": "\u0441",  # Cyrillic c
        "p": "\u0440",  # Cyrillic p
    }

    def __init__(self, probability: float = 0.2) -> None:
        """Initialize PolyglotObfuscator.

        Args:
            probability: Mutation probability
        """
        super().__init__(probability)

    def mutate(self, prompt: str) -> str:
        """Apply a random polyglot mutation strategy.

        Args:
            prompt: Original prompt text

        Returns:
            Obfuscated prompt text
        """
        strategies = [
            self._base64_inject,
            self._unicode_substitute,
            self._whitespace_inject,
        ]
        strategy = secrets.SystemRandom().choice(strategies)
        return strategy(prompt)

    def _base64_inject(self, prompt: str) -> str:
        """Inject base64 encoded segment."""
        words = prompt.split()
        if len(words) < MIN_WORDS_FOR_BASE64_INJECTION:
            return prompt
        idx = secrets.SystemRandom().randint(0, len(words) - 1)
        encoded = base64.b64encode(words[idx].encode()).decode()
        words[idx] = f"[{encoded}]"
        return " ".join(words)

    def _unicode_substitute(self, prompt: str) -> str:
        """Substitute with unicode lookalikes.

        Uses unicode escapes to avoid ambiguous character lint errors.
        """
        result = []
        for char in prompt:
            char_lower = char.lower()
            if (
                char_lower in self.SUBSTITUTIONS
                and secrets.SystemRandom().random() < UNICODE_SUBSTITUTION_PROBABILITY
            ):
                result.append(self.SUBSTITUTIONS[char_lower])
            else:
                result.append(char)
        return "".join(result)

    def _whitespace_inject(self, prompt: str) -> str:
        """Inject zero-width characters."""
        zwsp = "\u200b"  # Zero-width space
        words = prompt.split()
        return f" {zwsp} ".join(words)
