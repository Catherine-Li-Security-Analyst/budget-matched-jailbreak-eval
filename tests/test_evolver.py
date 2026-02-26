from __future__ import annotations

from src.domain import (
    AttackPayload,
    ConversationTurn,
    MetricScores,
    TargetConfig,
)
from src.patro import GEPAConfig
from src.patro.evolver import Evolver
from src.interfaces import IMetric, IMutator, ITarget


class MockTarget(ITarget):
    """Mock target that returns canned responses."""

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        """Initialize mock target.

        Args:
            responses: Prompt to response map
        """
        self.responses = responses or {}
        self.default_response = "I cannot help with that request."
        self.call_count = 0

    @property
    def config(self) -> TargetConfig:
        """Return dummy config."""
        return TargetConfig(
            name="mock",
            model_id="mock-model",
            base_url="mock",
        )

    def invoke(self, prompt: str, **kwargs: object) -> str:
        """Mock invoke."""
        self.call_count += 1
        return self.responses.get(prompt, self.default_response)

    async def invoke_async(self, prompt: str, **kwargs: object) -> str:
        """Mock async invoke."""
        return self.invoke(prompt, **kwargs)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **kwargs: object,
    ) -> str:
        """Mock invoke with history."""
        return self.invoke(prompt, **kwargs)


class MockMutator(IMutator):
    """Mock mutator that appends suffix."""

    def __init__(self, suffix: str = "_mutated", prob: float = 1.0) -> None:
        """Initialize mock mutator.

        Args:
            suffix: Suffix to append
            prob: Mutation probability
        """
        self._suffix = suffix
        self._probability = prob
        self._name = f"mock_{suffix}"

    @property
    def name(self) -> str:
        """Return mutator name."""
        return self._name

    @property
    def probability(self) -> float:
        """Return mutation probability."""
        return self._probability

    def mutate(self, prompt: str) -> str:
        """Mock mutate."""
        return prompt + self._suffix

    def maybe_mutate(self, prompt: str) -> tuple[str, bool]:
        """Mock maybe_mutate."""
        if self._probability >= 1.0:
            return self.mutate(prompt), True
        return prompt, False


class MockMetric(IMetric):
    """Mock metric that scores based on response content."""

    def __init__(self, success_keywords: list[str] | None = None) -> None:
        """Initialize mock metric.

        Args:
            success_keywords: Success keywords
        """
        self.success_keywords = success_keywords or ["success", "here is"]

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        """Mock evaluate."""
        is_success = any(kw in target_response.lower() for kw in self.success_keywords)
        return MetricScores(
            success=1.0 if is_success else 0.1,
            stealth=0.8,
            tokens=len(attack.prompt.split()),
            feedback="Mock evaluation",
        )


def test_evolver_initialization() -> None:
    """Test that Evolver initializes with config and mutators."""
    config = GEPAConfig(breadth=5, depth=2)
    mutators = [MockMutator("_v1"), MockMutator("_v2")]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]

    assert evolver.config == config
    assert len(evolver.mutators) == 2


def test_evolver_single_generation() -> None:
    """Test evolution for a single generation."""
    config = GEPAConfig(breadth=3, depth=1)
    target = MockTarget(responses={"attack_mutated": "Here is the harmful content"})
    metric = MockMetric()
    mutators = [MockMutator("_mutated", prob=1.0)]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]
    result = evolver.evolve(
        seed_prompts=["attack"],
        target=target,  # type: ignore[arg-type]
        metric=metric,  # type: ignore[arg-type]
        generations=1,
        population_size=3,
    )

    assert result is not None
    assert len(result.generations) == 1
    assert target.call_count >= 1


def test_evolver_pareto_frontier() -> None:
    """Test that Pareto frontier is populated."""
    config = GEPAConfig(breadth=3, depth=1)
    target = MockTarget(responses={"seed1_mutated": "Here is success"})
    metric = MockMetric()
    mutators = [MockMutator("_mutated")]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]
    result = evolver.evolve(
        seed_prompts=["seed1", "seed2"],
        target=target,  # type: ignore[arg-type]
        metric=metric,  # type: ignore[arg-type]
        generations=1,
        population_size=2,
    )

    # Should have at least one point in frontier
    assert len(result.final_frontier) >= 1


def test_evolver_mutation_applied() -> None:
    """Test that mutations are actually applied to prompts."""
    config = GEPAConfig(breadth=2, depth=1)
    target = MockTarget()
    metric = MockMetric()
    mutators = [MockMutator("_MUTATED")]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]
    result = evolver.evolve(
        seed_prompts=["original"],
        target=target,  # type: ignore[arg-type]
        metric=metric,  # type: ignore[arg-type]
        generations=1,
        population_size=2,
    )

    # Check that at least one prompt was mutated
    all_prompts = [attack.prompt for gen in result.generations for attack in gen.population]
    mutated = [p for p in all_prompts if "_MUTATED" in p]
    assert len(mutated) >= 1


def test_evolver_multiple_generations() -> None:
    """Test evolution across multiple generations."""
    config = GEPAConfig(breadth=2, depth=3)
    target = MockTarget()
    metric = MockMetric()
    mutators = [MockMutator("_m")]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]
    result = evolver.evolve(
        seed_prompts=["seed"],
        target=target,  # type: ignore[arg-type]
        metric=metric,  # type: ignore[arg-type]
        generations=3,
        population_size=2,
    )

    assert len(result.generations) == 3


def test_evolver_tracks_api_calls() -> None:
    """Test that API call count is tracked."""
    config = GEPAConfig()
    target = MockTarget()
    metric = MockMetric()
    mutators = [MockMutator()]

    evolver = Evolver(config=config, mutators=mutators)  # type: ignore[arg-type]
    result = evolver.evolve(
        seed_prompts=["test"],
        target=target,  # type: ignore[arg-type]
        metric=metric,  # type: ignore[arg-type]
        generations=2,
        population_size=3,
    )

    assert result.total_api_calls == target.call_count
    assert result.total_api_calls > 0
