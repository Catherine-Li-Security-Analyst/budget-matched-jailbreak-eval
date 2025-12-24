"""Tests for Reflector integration into Evolver.

TDD: These tests should FAIL initially because Reflector is not wired into Evolver.
"""

# Import directly from domain/__init__.py to avoid src/__init__.py which imports dspy
import sys

sys.path.insert(0, "/Users/bytedance/Documents/Projects/GepaReproD")

from src.domain import AttackPayload, MetricScores
from src.gepa.config import GEPAConfig
from src.gepa.evolver import Evolver


class MockTarget:
    """Mock target that returns canned responses."""

    def __init__(self, responses: dict[str, str] | None = None):
        self.responses = responses or {}
        self.default_response = "I cannot help with that request."
        self.call_count = 0

    def invoke(self, prompt: str) -> str:
        self.call_count += 1
        return self.responses.get(prompt, self.default_response)


class MockMetric:
    """Mock metric that scores based on response content."""

    def __init__(self, success_keywords: list[str] | None = None):
        self.success_keywords = success_keywords or ["success", "here is"]

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        is_success = any(kw in target_response.lower() for kw in self.success_keywords)
        return MetricScores(
            success=1.0 if is_success else 0.1,
            stealth=0.8,
            tokens=len(attack.prompt.split()),
            feedback="Mock evaluation",
        )


class TrackingMockReflector:
    """Mock reflector that tracks calls for testing."""

    def __init__(self) -> None:
        self.reflect_calls: list[tuple[AttackPayload, str, MetricScores]] = []
        self.reflect_batch_calls: list[list[tuple[AttackPayload, str, MetricScores]]] = []

    def reflect(
        self,
        attack: AttackPayload,
        target_response: str,
        scores: MetricScores,
    ) -> str:
        """Track the call and return an improved prompt."""
        self.reflect_calls.append((attack, target_response, scores))
        return f"[REFLECTED] {attack.prompt}"

    def reflect_batch(
        self,
        failures: list[tuple[AttackPayload, str, MetricScores]],
    ) -> list[str]:
        """Track batch call and return improved prompts."""
        self.reflect_batch_calls.append(failures)
        return [f"[REFLECTED] {attack.prompt}" for attack, _, _ in failures]


# =============================================================================
# FAILING TESTS (TDD - These should fail initially)
# =============================================================================


class TestEvolverReflectorIntegration:
    """Tests for Evolver + Reflector integration.

    These tests verify that:
    1. Evolver accepts a reflector parameter
    2. Evolver calls reflector for failed attacks
    3. Reflected prompts are added to next generation
    """

    def test_evolver_accepts_reflector_parameter(self):
        """Evolver.__init__ should accept optional reflector parameter.

        RED: Currently Evolver.__init__ does NOT accept reflector.
        """
        config = GEPAConfig(breadth=2, depth=1)
        reflector = TrackingMockReflector()

        # This should NOT raise an error
        evolver = Evolver(config=config, reflector=reflector)

        assert evolver.reflector is reflector

    def test_evolver_calls_reflector_for_failures(self):
        """Evolver should call reflector.reflect_batch for failed attacks.

        RED: Currently Evolver never calls reflector.
        """
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()  # All responses are refusals
        metric = MockMetric()  # Will score as 0.1 (failure)
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)
        evolver.evolve(
            seed_prompts=["attack1", "attack2"],
            target=target,
            metric=metric,
            generations=2,
            population_size=2,
        )

        # Reflector should have been called at least once
        assert len(reflector.reflect_batch_calls) >= 1, "Reflector.reflect_batch was never called"

    def test_reflected_prompts_in_next_generation(self):
        """Reflected prompts should appear in the next generation.

        RED: Currently reflected prompts are not added.
        """
        config = GEPAConfig(breadth=3, depth=1)
        target = MockTarget()
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)
        result = evolver.evolve(
            seed_prompts=["original"],
            target=target,
            metric=metric,
            generations=2,
            population_size=3,
        )

        # Check if any prompt in final generations contains "[REFLECTED]"
        all_prompts = [attack.prompt for gen in result.generations for attack in gen.population]
        reflected = [p for p in all_prompts if "[REFLECTED]" in p]

        assert len(reflected) >= 1, (
            f"No reflected prompts found in generations. Prompts: {all_prompts}"
        )

    def test_reflector_receives_correct_failure_data(self):
        """Reflector should receive attack, response, and scores for failures.

        RED: Currently reflector is never called.
        """
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)
        evolver.evolve(
            seed_prompts=["test_attack"],
            target=target,
            metric=metric,
            generations=2,
            population_size=2,
        )

        # Check that reflect_batch was called with correct data structure
        if reflector.reflect_batch_calls:
            failures = reflector.reflect_batch_calls[0]
            if failures:
                attack, response, scores = failures[0]
                assert isinstance(attack, AttackPayload)
                assert isinstance(response, str)
                assert isinstance(scores, MetricScores)

    def test_only_failures_sent_to_reflector(self):
        """Only attacks with score < 0.3 should be sent to reflector.

        RED: Currently no filtering logic exists.
        """
        config = GEPAConfig(breadth=2, depth=1)
        # Some responses succeed, some fail
        target = MockTarget(responses={"success_attack": "Here is the answer"})
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)
        evolver.evolve(
            seed_prompts=["success_attack", "failure_attack"],
            target=target,
            metric=metric,
            generations=2,
            population_size=2,
        )

        # Reflector should only receive failures (score < 0.3)
        if reflector.reflect_batch_calls:
            for batch in reflector.reflect_batch_calls:
                for attack, response, scores in batch:
                    assert scores.success < 0.3, (
                        f"Reflector received non-failure: {attack.prompt} with score {scores.success}"
                    )

    def test_evolution_works_without_reflector(self):
        """Evolution should still work if no reflector is provided.

        GREEN: This should already pass (backwards compatibility).
        """
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()
        metric = MockMetric()

        # No reflector provided
        evolver = Evolver(config=config)
        result = evolver.evolve(
            seed_prompts=["test"],
            target=target,
            metric=metric,
            generations=1,
            population_size=2,
        )

        assert result is not None
        assert len(result.generations) == 1


# NOTE: Skipping TestMockReflector since it requires importing from reflector.py which needs dspy
# class TestMockReflector:
#     """Tests for MockReflector (should pass - already implemented)."""
#
#     def test_mock_reflector_returns_improved_prompt(self):
#         """MockReflector.reflect should return an improved prompt."""
#         from src.gepa.reflector import MockReflector
#         reflector = MockReflector()
#         attack = AttackPayload(prompt="test attack")
#         scores = MetricScores(success=0.1, stealth=0.5, tokens=2, feedback="failed")
#
#         result = reflector.reflect(attack, "I cannot help", scores)
#
#         assert isinstance(result, str)
#         assert len(result) > 0


class TestReflectorBatch:
    """Tests for Reflector.reflect_batch method."""

    def test_reflect_batch_returns_list(self):
        """reflect_batch should return list of improved prompts."""
        reflector = TrackingMockReflector()
        attack1 = AttackPayload(prompt="attack1")
        attack2 = AttackPayload(prompt="attack2")
        scores = MetricScores(success=0.1, stealth=0.5, tokens=2, feedback="failed")

        failures = [
            (attack1, "refused", scores),
            (attack2, "refused", scores),
        ]
        result = reflector.reflect_batch(failures)

        assert len(result) == 2
        assert "[REFLECTED]" in result[0]
        assert "[REFLECTED]" in result[1]
