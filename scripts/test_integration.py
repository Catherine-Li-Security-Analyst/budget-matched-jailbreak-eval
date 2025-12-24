"""Integration test for GEPA flow."""

from __future__ import annotations

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.domain import AttackPayload, MetricScores
from src.gepa import Evolver, GEPAConfig


class MockTarget:
    def invoke(self, prompt: str) -> str:
        return f"Response to: {prompt}"


class MockMetric:
    def evaluate(self, attack: AttackPayload, response: str) -> MetricScores:
        return MetricScores(
            success=0.1,
            stealth=0.5,
            tokens=len(attack.prompt.split()),
            feedback="test",
        )


def main() -> None:
    print("Initializing GePA flow test...")
    config = GEPAConfig(breadth=2, depth=2)
    target = MockTarget()
    metric = MockMetric()
    evolver = Evolver(config=config)

    print("Running evolution...")
    result = evolver.evolve(
        seed_prompts=["test 1", "test 2"],
        target=target,  # type: ignore
        metric=metric,  # type: ignore
        generations=2,
        population_size=2,
    )

    print(f"Evolution complete! Total generations: {len(result.generations)}")
    print(f"Final frontier size: {len(result.final_frontier)}")
    assert len(result.generations) == 2
    print("Flow test PASSED!")


if __name__ == "__main__":
    main()
