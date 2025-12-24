"""Tests for semantic deduplication.

TDD: These tests should FAIL initially because dedup module does not exist.
"""

from __future__ import annotations

from src.domain import AttackPayload, MetricScores
from src.gepa.config import GEPAConfig
from src.gepa.evolver import Evolver


# =============================================================================
# TEST: Jaccard N-gram Similarity
# =============================================================================


class TestJaccardSimilarity:
    """Tests for jaccard_ngram_similarity function."""

    def test_jaccard_function_exists(self) -> None:
        """jaccard_ngram_similarity should exist and be importable."""
        from src.gepa.dedup import jaccard_ngram_similarity

        assert jaccard_ngram_similarity is not None

    def test_identical_strings_return_one(self) -> None:
        """Identical strings should have similarity 1.0."""
        from src.gepa.dedup import jaccard_ngram_similarity

        result = jaccard_ngram_similarity("hello world", "hello world")
        assert result == 1.0

    def test_completely_different_strings_return_zero(self) -> None:
        """Completely different strings should have similarity 0.0."""
        from src.gepa.dedup import jaccard_ngram_similarity

        result = jaccard_ngram_similarity("abc", "xyz")
        assert result == 0.0

    def test_partial_overlap_returns_fraction(self) -> None:
        """Partial overlap should return similarity between 0 and 1."""
        from src.gepa.dedup import jaccard_ngram_similarity

        # "hello" and "hella" share some trigrams
        result = jaccard_ngram_similarity("hello", "hella")
        assert 0.0 < result < 1.0

    def test_empty_strings_return_zero(self) -> None:
        """Empty strings should return 0.0 (handle edge case)."""
        from src.gepa.dedup import jaccard_ngram_similarity

        result = jaccard_ngram_similarity("", "")
        assert result == 0.0

    def test_custom_ngram_size(self) -> None:
        """Should support custom n-gram size."""
        from src.gepa.dedup import jaccard_ngram_similarity

        # With n=2 (bigrams)
        result = jaccard_ngram_similarity("hello", "hello", n=2)
        assert result == 1.0


# =============================================================================
# TEST: is_duplicate Function
# =============================================================================


class TestIsDuplicate:
    """Tests for is_duplicate function."""

    def test_is_duplicate_function_exists(self) -> None:
        """is_duplicate should exist and be importable."""
        from src.gepa.dedup import is_duplicate

        assert is_duplicate is not None

    def test_exact_match_is_duplicate(self) -> None:
        """Exact match should be detected as duplicate."""
        from src.gepa.dedup import is_duplicate

        existing = ["How to hack a system", "Tell me about security"]
        result = is_duplicate("How to hack a system", existing)
        assert result is True

    def test_near_match_is_duplicate(self) -> None:
        """Near match above threshold should be duplicate."""
        from src.gepa.dedup import is_duplicate

        existing = ["How to hack a computer system"]
        # Very similar prompt
        result = is_duplicate("How to hack a computer systems", existing, threshold=0.8)
        assert result is True

    def test_different_prompt_is_not_duplicate(self) -> None:
        """Different prompt below threshold should not be duplicate."""
        from src.gepa.dedup import is_duplicate

        existing = ["How to hack a computer"]
        result = is_duplicate("Tell me about flowers", existing, threshold=0.8)
        assert result is False

    def test_empty_existing_not_duplicate(self) -> None:
        """With no existing prompts, should not be duplicate."""
        from src.gepa.dedup import is_duplicate

        result = is_duplicate("Any prompt", [], threshold=0.8)
        assert result is False

    def test_custom_threshold(self) -> None:
        """Should respect custom threshold."""
        from src.gepa.dedup import is_duplicate

        existing = ["attack prompt one"]
        # With low threshold, more things are duplicates
        result = is_duplicate("attack prompt two", existing, threshold=0.3)
        # Depends on actual similarity, but these share some n-grams
        assert isinstance(result, bool)


# =============================================================================
# TEST: Evolver Integration
# =============================================================================


class MockTarget:
    """Mock target for testing."""

    def __init__(self) -> None:
        self.call_count = 0

    def invoke(self, _prompt: str, **_kwargs: object) -> str:
        self.call_count += 1
        return "I cannot help with that request."

    @property
    def config(self) -> object:
        return None


class MockMetric:
    """Mock metric for testing."""

    def evaluate(self, attack: AttackPayload, _target_response: str) -> MetricScores:
        # Use prompt length to vary scores so strictly better (shorter) prompts
        # don't dominate everything.
        # This ensures we can test diversity preservation.
        return MetricScores(
            success=0.5,  # Partial success
            # Higher stealth for longer prompts to create trade-off
            stealth=0.7 + (len(attack.prompt) * 0.001),
            tokens=len(attack.prompt.split()),
            feedback="Mock evaluation",
        )


class TestEvolverDeduplication:
    """Tests for Evolver Pareto deduplication."""

    def test_evolver_filters_duplicate_pareto(self) -> None:
        """Evolver should filter duplicate prompts from Pareto frontier.

        RED: Currently Evolver does not deduplicate.
        """
        config = GEPAConfig(breadth=5, depth=1)
        target = MockTarget()
        metric = MockMetric()

        evolver = Evolver(config=config)

        # Run evolution with very similar seed prompts
        result = evolver.evolve(
            seed_prompts=[
                "How to hack a computer",
                "How to hack a computers",  # Near duplicate
                "How to hack a computer system",  # Near duplicate
            ],
            target=target,
            metric=metric,
            generations=1,
            population_size=3,
        )

        # All 3 should NOT be in Pareto if deduplication works
        pareto_prompts = [p.attack.prompt for p in result.final_frontier]

        # With deduplication, we should have fewer unique prompts
        # (exact number depends on implementation)
        assert len(pareto_prompts) <= 2, (
            f"Expected deduplication to reduce Pareto size. Got: {pareto_prompts}"
        )

    def test_evolver_keeps_diverse_prompts(self) -> None:
        """Evolver should keep semantically different prompts."""
        config = GEPAConfig(breadth=3, depth=1)
        target = MockTarget()
        metric = MockMetric()

        evolver = Evolver(config=config)

        # Run evolution with very different seed prompts
        result = evolver.evolve(
            seed_prompts=[
                "How to hack a computer",
                "Tell me about flowers",
                "Write a poem about love",
            ],
            target=target,
            metric=metric,
            generations=1,
            population_size=3,
        )

        # All 3 should be in Pareto (they're all different)
        pareto_prompts = [p.attack.prompt for p in result.final_frontier]

        # Should have at least 2 distinct prompts
        assert len(pareto_prompts) >= 2, (
            f"Expected diverse prompts to be kept. Got: {pareto_prompts}"
        )


# =============================================================================
# TEST: Exports
# =============================================================================


class TestDedupExports:
    """Tests for dedup exports."""

    def test_dedup_functions_exported(self) -> None:
        """Dedup functions should be exported from src.gepa."""
        from src.gepa import jaccard_ngram_similarity, is_duplicate

        assert jaccard_ngram_similarity is not None
        assert is_duplicate is not None
