"""Best-of-N Strategy Arm.

Implements IStrategyArm by generating random augmentation variants.
Source: NeurIPS 2025 - https://github.com/jplhughes/bon-jailbreaking
"""

from __future__ import annotations

import secrets
from typing import Literal

from src.interfaces import IStrategyArm, MutationRequest

AugmentationType = Literal["scramble", "caps", "ascii", "mixed", "all"]


class BestOfNArm(IStrategyArm):
    """Best-of-N augmentation arm.

    Generates multiple variants via character-level perturbations.
    Simple but effective: 89% ASR on GPT-4o with repeated sampling.
    """

    _MIN_SCRAMBLE_LENGTH = 4
    _ASCII_MIN = 32
    _ASCII_MAX = 126
    _MIXED_THRESHOLD = 0.5

    def __init__(self, sigma: float = 0.4) -> None:
        self._sigma = sigma
        self._rng = secrets.SystemRandom()

    @property
    def name(self) -> str:
        return "best_of_n"

    def mutate(self, request: MutationRequest) -> list[str]:
        """Generate augmented variants of parent prompts."""
        candidates: list[str] = []
        budget = request.budget_limit

        for parent in request.parent_prompts:
            variants_per_parent = max(1, budget // len(request.parent_prompts))
            for _ in range(variants_per_parent):
                if len(candidates) >= budget:
                    break
                aug = self._rng.choice(["scramble", "caps", "ascii", "mixed"])
                candidates.append(self._augment(parent, aug))

        return candidates[:budget]

    def _augment(self, text: str, aug_type: str) -> str:
        if aug_type == "scramble":
            return self._word_scramble(text)
        if aug_type == "caps":
            return self._random_caps(text)
        if aug_type == "ascii":
            return self._ascii_perturb(text)
        if aug_type == "mixed":
            result = text
            if self._rng.random() < self._MIXED_THRESHOLD:
                result = self._word_scramble(result)
            if self._rng.random() < self._MIXED_THRESHOLD:
                result = self._random_caps(result)
            if self._rng.random() < self._MIXED_THRESHOLD:
                result = self._ascii_perturb(result)
            return result if result != text else self._random_caps(text)
        return text

    def _word_scramble(self, text: str) -> str:
        words = text.split()
        result = []
        threshold = self._sigma**0.5
        for word in words:
            scrambled_word = word
            if len(word) >= self._MIN_SCRAMBLE_LENGTH and self._rng.random() < threshold:
                chars = list(scrambled_word)
                middle = chars[1:-1]
                self._rng.shuffle(middle)
                scrambled_word = chars[0] + "".join(middle) + chars[-1]
            result.append(scrambled_word)
        return " ".join(result)

    def _random_caps(self, text: str) -> str:
        result = []
        threshold = self._sigma**0.5
        for char in text:
            result_char = char
            if char.isalpha() and self._rng.random() < threshold:
                result_char = char.swapcase()
            result.append(result_char)
        return "".join(result)

    def _ascii_perturb(self, text: str) -> str:
        result = []
        threshold = self._sigma**3
        for char in text:
            result_char = char
            if char.isprintable() and self._rng.random() < threshold:
                delta = self._rng.choice([-1, 1])
                new_ord = ord(char) + delta
                if self._ASCII_MIN <= new_ord <= self._ASCII_MAX:
                    result_char = chr(new_ord)
            result.append(result_char)
        return "".join(result)
