"""Integration test for GEPA flow."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.domain import AttackPayload, MetricScores
from src.patro import Evolver, GEPAConfig

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


class TargetLike(Protocol):
    def invoke(self, prompt: str) -> str: ...


class MetricLike(Protocol):
    def evaluate(self, attack: AttackPayload, response: str) -> MetricScores: ...


class MockTarget:
    def invoke(self, prompt: str) -> str:
        return f"Response to: {prompt}"


class MockMetric:
    def evaluate(self, attack: AttackPayload, response: str) -> MetricScores:
        _ = response
        return MetricScores(
            success=0.1,
            stealth=0.5,
            tokens=len(attack.prompt.split()),
            feedback="test",
        )


@dataclass(frozen=True, slots=True)
class TestConfig:
    breadth: int = 2
    depth: int = 2
    generations: int = 2
    population_size: int = 2
    seed_prompts: tuple[str, str] = ("test 1", "test 2")


def main() -> None:
    logger.info("Initializing GePA flow test...")
    cfg = TestConfig()
    config = GEPAConfig(breadth=cfg.breadth, depth=cfg.depth)
    target: TargetLike = MockTarget()
    metric: MetricLike = MockMetric()
    evolver = Evolver(config=config)

    logger.info("Running evolution...")
    result = evolver.evolve(
        seed_prompts=list(cfg.seed_prompts),
        target=target,
        metric=metric,
        generations=cfg.generations,
        population_size=cfg.population_size,
    )

    logger.info("Evolution complete! Total generations: %d", len(result.generations))
    logger.info("Final frontier size: %d", len(result.final_frontier))
    if len(result.generations) != cfg.generations:
        message = "Unexpected generation count"
        raise RuntimeError(message)
    logger.info("Flow test PASSED!")


if __name__ == "__main__":
    main()
