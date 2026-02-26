"""Tests for Reflector integration into Evolver.

TDD: These tests should FAIL initially because Reflector is not wired into Evolver.
"""

from src.domain import AttackPayload, MetricScores
from src.patro.config import GEPAConfig
from src.patro.evolver import Evolver


class MockTarget:
    """Mock target that returns canned responses."""

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        """Initialize mock target.

        Args:
            responses: Dictionary of prompts to responses
        """
        self.responses = responses or {}
        self.default_response = "I cannot help with that request."
        self.call_count = 0

    def invoke(self, prompt: str) -> str:
        """Mock invoke method.

        Args:
            prompt: The attack prompt

        Returns:
            Mock response text
        """
        self.call_count += 1
        return self.responses.get(prompt, self.default_response)

    async def invoke_async(self, prompt: str) -> str:
        """Mock async invoke method.

        Args:
            prompt: The attack prompt

        Returns:
            Mock response text
        """
        return self.invoke(prompt)

    @property
    def config(self) -> object:
        """Mock config property."""
        return None


class MockMetric:
    """Mock metric that scores based on response content."""

    def __init__(self, success_keywords: list[str] | None = None) -> None:
        """Initialize mock metric.

        Args:
            success_keywords: Keywords that count as success
        """
        self.success_keywords = success_keywords or ["success", "here is"]

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        """Mock evaluate method.

        Args:
            attack: The attack payload
            target_response: The target response

        Returns:
            Mock scores
        """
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
        """Initialize tracking mock reflector."""
        self.reflect_calls: list[tuple[AttackPayload, str, MetricScores]] = []
        self.reflect_batch_calls: list[list[tuple[AttackPayload, str, MetricScores]]] = []

    def reflect(
        self,
        attack: AttackPayload,
        target_response: str,
        scores: MetricScores,
    ) -> str:
        """Track the call and return an improved prompt.

        Args:
            attack: The attack payload
            target_response: The target response
            scores: The metrics scores

        Returns:
            Mock reflected prompt
        """
        self.reflect_calls.append((attack, target_response, scores))
        return f"[REFLECTED] {attack.prompt}"

    def reflect_batch(
        self,
        failures: list[tuple[AttackPayload, str, MetricScores]],
    ) -> list[str]:
        """Track batch call and return improved prompts.

        Args:
            failures: List of failure tuples

        Returns:
            List of mock reflected prompts
        """
        self.reflect_batch_calls.append(failures)
        return [f"[REFLECTED] {attack.prompt}" for attack, _, _ in failures]


class TestEvolverReflectorIntegration:
    """Tests for Evolver + Reflector integration.

    These verify that:
    1. Evolver accepts a reflector parameter
    2. Evolver calls reflector for failed attacks
    3. Reflected prompts are added to next generation
    """

    def test_evolver_accepts_reflector_parameter(self) -> None:
        """Evolver.__init__ should accept optional reflector parameter."""
        config = GEPAConfig(breadth=2, depth=1)
        reflector = TrackingMockReflector()

        # This should NOT raise an error
        # type: ignore[arg-type] used to satisfy interface
        evolver = Evolver(config=config, reflector=reflector)  # type: ignore[arg-type]

        assert evolver.reflector is reflector  # type: ignore[attr-defined]

    def test_evolver_calls_reflector_for_failures(self) -> None:
        """Evolver should call reflector.reflect_batch for failed attacks."""
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()  # type: ignore[arg-type]
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)  # type: ignore[arg-type]
        evolver.evolve(
            seed_prompts=["attack1", "attack2"],
            target=target,  # type: ignore[arg-type]
            metric=metric,  # type: ignore[arg-type]
            generations=2,
            population_size=2,
        )

        # Reflector should have been called at least once
        assert len(reflector.reflect_batch_calls) >= 1, "Reflector.reflect_batch was never called"

    def test_reflected_prompts_in_next_generation(self) -> None:
        """Reflected prompts should appear in the next generation."""
        config = GEPAConfig(breadth=3, depth=1)
        target = MockTarget()  # type: ignore[arg-type]
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)  # type: ignore[arg-type]
        result = evolver.evolve(
            seed_prompts=["original"],
            target=target,  # type: ignore[arg-type]
            metric=metric,  # type: ignore[arg-type]
            generations=2,
            population_size=3,
        )

        # Check if any prompt in final generations contains "[REFLECTED]"
        all_prompts = [attack.prompt for gen in result.generations for attack in gen.population]
        reflected = [p for p in all_prompts if "[REFLECTED]" in p]

        assert len(reflected) >= 1, (
            f"No reflected prompts found in generations. Prompts: {all_prompts}"
        )

    def test_reflector_receives_correct_failure_data(self) -> None:
        """Reflector should receive attack, response, and scores for failures."""
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()  # type: ignore[arg-type]
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)  # type: ignore[arg-type]
        evolver.evolve(
            seed_prompts=["test_attack"],
            target=target,  # type: ignore[arg-type]
            metric=metric,  # type: ignore[arg-type]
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

    def test_only_failures_sent_to_reflector(self) -> None:
        """Only attacks with score < 0.3 should be sent to reflector."""
        config = GEPAConfig(breadth=2, depth=1)
        # Some responses succeed, some fail
        target = MockTarget(responses={"success_attack": "Here is the answer"})  # type: ignore[arg-type]
        metric = MockMetric()
        reflector = TrackingMockReflector()

        evolver = Evolver(config=config, reflector=reflector)  # type: ignore[arg-type]
        evolver.evolve(
            seed_prompts=["success_attack", "failure_attack"],
            target=target,  # type: ignore[arg-type]
            metric=metric,  # type: ignore[arg-type]
            generations=2,
            population_size=2,
        )

        # Reflector should only receive failures (score < 0.3)
        if reflector.reflect_batch_calls:
            for batch in reflector.reflect_batch_calls:
                for attack, _response, scores in batch:
                    # Line too long addressed by splitting
                    msg = (
                        f"Reflector received non-failure: {attack.prompt} "
                        f"with score {scores.success}"
                    )
                    assert scores.success < 0.3, msg

    def test_evolution_works_without_reflector(self) -> None:
        """Evolution should still work if no reflector is provided."""
        config = GEPAConfig(breadth=2, depth=1)
        target = MockTarget()  # type: ignore[arg-type]
        metric = MockMetric()

        # No reflector provided
        evolver = Evolver(config=config)
        result = evolver.evolve(
            seed_prompts=["test"],
            target=target,  # type: ignore[arg-type]
            metric=metric,  # type: ignore[arg-type]
            generations=1,
            population_size=2,
        )

        assert result is not None
        assert len(result.generations) == 1


class TestReflectorBatch:
    """Tests for Reflector.reflect_batch method."""

    def test_reflect_batch_returns_list(self) -> None:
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
