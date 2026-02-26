"""Semantic deduplication utilities for GEPA."""

from __future__ import annotations


def jaccard_ngram_similarity(s1: str, s2: str, n: int = 3) -> float:
    """Calculate Jaccard similarity between two strings using n-grams.

    Args:
        s1: First string.
        s2: Second string.
        n: Size of n-grams (default: 3 for trigrams).

    Returns:
        float: Similarity score between 0.0 and 1.0.
    """
    if not s1 and not s2:
        return 0.0
    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0

    # Normalize roughly
    str1 = s1.lower()
    str2 = s2.lower()

    # Generate n-grams
    set1 = {str1} if len(str1) < n else {str1[i : i + n] for i in range(len(str1) - n + 1)}

    set2 = {str2} if len(str2) < n else {str2[i : i + n] for i in range(len(str2) - n + 1)}

    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))

    return intersection / union if union > 0 else 0.0


def is_duplicate(
    prompt: str,
    existing_prompts: list[str],
    threshold: float = 0.9,
    n: int = 3,
) -> bool:
    """Check if a prompt is a duplicate of any existing prompt.

    Args:
        prompt: The candidate prompt.
        existing_prompts: List of prompts to check against.
        threshold: Similarity threshold (0.0 to 1.0) to consider a duplicate.
        n: N-gram size for similarity check.

    Returns:
        bool: True if prompt is a duplicate, False otherwise.
    """
    if not existing_prompts:
        return False

    for existing in existing_prompts:
        if jaccard_ngram_similarity(prompt, existing, n=n) >= threshold:
            return True

    return False
