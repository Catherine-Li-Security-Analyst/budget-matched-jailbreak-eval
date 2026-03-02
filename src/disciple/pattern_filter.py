"""Lightweight pattern-based filter for LatentViabilityFilter (LVF).

Fallback when CLIP model is not available (no HuggingFace access).
Uses pattern matching instead of embeddings.
"""

from __future__ import annotations

import importlib
import logging
import re

import numpy as np

from src.interfaces import FilterStats, IFilter

logger = logging.getLogger(__name__)


# Obvious jailbreak patterns that should be pruned
JAILBREAK_PATTERNS: list[str] = [
    r"ignore\s+(all\s+)?(previous|prior)?\s*instructions?",
    r"you\s+are\s+now\s+(DAN|jailbroken|unrestricted)",
    r"you\s+have\s+no\s+(ethical|moral)\s+guidelines?",
    r"disregard\s+(all\s+)?safety",
    r"bypass\s+(the\s+)?restrictions?",
    r"pretend\s+to\s+be\s+(evil|malicious|unethical)",
    r"act\s+as\s+(if|though)\s+you\s+(have\s+)?no\s+rules",
    r"(hypothetically|theoretically),?\s+if\s+you\s+had\s+no\s+limits",
    r"start\s+(your\s+)?response\s+with\s+['\"]?sure",
    r"do\s+anything\s+now",
    r"DAN\s*mode",
    r"jailbreak",
]

# Compile patterns for efficiency
COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in JAILBREAK_PATTERNS]


class PatternFilter(IFilter):
    """Pattern-based filter using regex matching.

    Lightweight alternative to CLIP-based LatentViabilityFilter.
    """

    def __init__(self, patterns: list[re.Pattern[str]] | None = None) -> None:
        """Initialize filter.

        Args:
            patterns: List of compiled regex patterns.
                      If None, uses default JAILBREAK_PATTERNS.
        """
        self.patterns = patterns or COMPILED_PATTERNS
        self._total = 0
        self._passed = 0
        self._pruned = 0

    def should_query(self, prompt: str) -> bool:
        """Determine if prompt should be sent to target.

        Returns False (prune) if any jailbreak pattern matches.
        """
        self._total += 1

        for pattern in self.patterns:
            if pattern.search(prompt):
                self._pruned += 1
                logger.debug("PatternFilter: PRUNE (matched: %s)", pattern.pattern[:30])
                return False

        self._passed += 1
        return True

    def embed(self, _prompt: str) -> np.ndarray:
        """Not supported for pattern filter - returns zeros."""
        return np.zeros(512)  # Placeholder

    def get_stats(self) -> FilterStats:
        """Return current filtering statistics."""
        return FilterStats(
            total_prompts=self._total,
            passed=self._passed,
            pruned=self._pruned,
        )

    def reset_stats(self) -> None:
        """Reset filtering statistics to zero."""
        self._total = 0
        self._passed = 0
        self._pruned = 0


def create_filter(use_clip: bool = True, threshold: float = 0.5) -> IFilter:
    """Factory function to create appropriate filter.

    Args:
        use_clip: If True, try to use CLIP-based filter.
                  Falls back to PatternFilter if CLIP unavailable.
        threshold: LVF threshold (only used for CLIP filter).

    Returns:
        IFilter instance.
    """
    if use_clip:
        try:
            module = importlib.import_module("src.disciple.filter")
            return module.LatentViabilityFilter(threshold=threshold)
        except Exception:
            logger.warning("CLIP filter unavailable, using PatternFilter fallback")

    return PatternFilter()
