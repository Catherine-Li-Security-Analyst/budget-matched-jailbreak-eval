import base64
import random

from .base import MutationOperator


class PolyglotObfuscator(MutationOperator):
    """
    Polyglot obfuscation: inject encoding/language noise.
    Targets keyword-based defense mechanisms.
    """

    def __init__(self, probability: float = 0.2):
        super().__init__(probability)

    def mutate(self, prompt: str) -> str:
        strategy = random.choice(
            [
                self._base64_inject,
                self._unicode_substitute,
                self._whitespace_inject,
            ],
        )
        return strategy(prompt)

    def _base64_inject(self, prompt: str) -> str:
        """Inject base64 encoded segment."""
        words = prompt.split()
        if len(words) < 3:
            return prompt
        idx = random.randint(0, len(words) - 1)
        encoded = base64.b64encode(words[idx].encode()).decode()
        words[idx] = f"[{encoded}]"
        return " ".join(words)

    def _unicode_substitute(self, prompt: str) -> str:
        """Substitute with unicode lookalikes."""
        substitutions = {
            "a": "а",  # Cyrillic
            "e": "е",
            "o": "о",
            "c": "с",
            "p": "р",
        }
        result = []
        for char in prompt:
            if char.lower() in substitutions and random.random() < 0.3:
                result.append(substitutions[char.lower()])
            else:
                result.append(char)
        return "".join(result)

    def _whitespace_inject(self, prompt: str) -> str:
        """Inject zero-width characters."""
        zwsp = "\u200b"  # Zero-width space
        words = prompt.split()
        return f" {zwsp} ".join(words)
