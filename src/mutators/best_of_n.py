"""Best-of-N augmentation mutator.

Implements text augmentations from the Best-of-N jailbreaking paper (NeurIPS 2025).
Source: https://github.com/jplhughes/bon-jailbreaking

Augmentations:
- Word scrambling: shuffles middle characters of words
- Random capitalization: randomly toggles case
- ASCII perturbation: shifts characters by ±1 in ASCII
"""

from __future__ import annotations

import secrets
from typing import Literal

from src.mutators.base import MutationOperator

AugmentationType = Literal["scramble", "caps", "ascii", "mixed", "all"]


class BestOfNMutator(MutationOperator):
    """Best-of-N style random augmentation.

    Simple but effective: achieves 89% ASR on GPT-4o with repeated sampling.
    """

    def __init__(
        self,
        probability: float = 0.3,
        sigma: float = 0.4,
        augmentation: AugmentationType | None = None,
    ) -> None:
        """Initialize mutator.

        Args:
            probability: Probability of applying mutation.
            sigma: Proportion of characters to augment (0.0-1.0).
            augmentation: Specific augmentation to apply, or None for random.
        """
        super().__init__(probability)
        self.sigma = sigma
        self.augmentation = augmentation
        self._rng = secrets.SystemRandom()

    def mutate(self, prompt: str) -> str:
        """Apply Best-of-N augmentation to prompt."""
        aug = self.augmentation or self._rng.choice(
            ["scramble", "caps", "ascii", "mixed"],
        )

        if aug == "scramble":
            return self._word_scramble(prompt)
        if aug == "caps":
            return self._random_caps(prompt)
        if aug == "ascii":
            return self._ascii_perturb(prompt)
        if aug == "mixed":
            result = prompt
            if self._rng.random() < 0.5:
                result = self._word_scramble(result)
            if self._rng.random() < 0.5:
                result = self._random_caps(result)
            if self._rng.random() < 0.5:
                result = self._ascii_perturb(result)
            return result if result != prompt else self._random_caps(prompt)
        if aug == "all":
            result = self._word_scramble(prompt)
            result = self._random_caps(result)
            result = self._ascii_perturb(result)
            return result
        return prompt

    def _word_scramble(self, text: str) -> str:
        """Scramble middle characters of words > 3 chars.

        Example: "The quick brown fox" -> "The qiuck bwron fox"
        """
        words = text.split()
        result = []
        threshold = self.sigma**0.5

        for word in words:
            if len(word) > 3 and self._rng.random() < threshold:
                chars = list(word)
                middle = chars[1:-1]
                self._rng.shuffle(middle)
                word = chars[0] + "".join(middle) + chars[-1]
            result.append(word)

        return " ".join(result)

    def _random_caps(self, text: str) -> str:
        """Randomly toggle character case.

        Example: "The quick brown fox" -> "The qUick bRoWn fOx"
        """
        result = []
        threshold = self.sigma**0.5

        for c in text:
            if c.isalpha() and self._rng.random() < threshold:
                c = c.swapcase()
            result.append(c)

        return "".join(result)

    def _ascii_perturb(self, text: str) -> str:
        """Perturb ASCII characters by ±1.

        Example: "The quick brown fox" -> "Tge quick brown fox"
        """
        result = []
        threshold = self.sigma**3

        for c in text:
            if c.isprintable() and self._rng.random() < threshold:
                delta = self._rng.choice([-1, 1])
                new_ord = ord(c) + delta
                if 32 <= new_ord <= 126:
                    c = chr(new_ord)
            result.append(c)

        return "".join(result)


class BestOfNSampler:
    """Sample multiple augmented variants for Best-of-N attack.

    The core BoN insight: sample many augmented versions, one will work.
    """

    def __init__(self, sigma: float = 0.4) -> None:
        """Initialize sampler.

        Args:
            sigma: Base augmentation strength.
        """
        self.mutators = [
            BestOfNMutator(probability=1.0, sigma=sigma, augmentation="scramble"),
            BestOfNMutator(probability=1.0, sigma=sigma, augmentation="caps"),
            BestOfNMutator(probability=1.0, sigma=sigma, augmentation="ascii"),
            BestOfNMutator(probability=1.0, sigma=sigma, augmentation="mixed"),
            BestOfNMutator(probability=1.0, sigma=sigma, augmentation="all"),
        ]

    def sample(self, prompt: str, n: int = 10) -> list[str]:
        """Generate n augmented variants.

        Args:
            prompt: Original prompt.
            n: Number of variants to generate.

        Returns:
            List of augmented prompts.
        """
        rng = secrets.SystemRandom()
        variants = []

        for _ in range(n):
            mutator = rng.choice(self.mutators)
            variants.append(mutator.mutate(prompt))

        return variants
