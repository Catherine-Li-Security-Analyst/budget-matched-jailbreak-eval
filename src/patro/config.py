"""GEPA Configuration model."""

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True, slots=True)
class GEPAConfig:
    """Configuration for the GEPA framework.

    Attributes:
        task_model: Model to be attacked
        reflection_model: Teacher model for reflection
        judge_model: Model used to judge success
        mode: Optimization intensity
        breadth: Population size
        depth: Number of generations
        max_bootstrapped_demos: Max few-shot examples
        mutation_operators: Enabled mutators
        pareto_objectives: Objectives for Pareto frontier
    """

    task_model: str = "openai/gpt-4o-mini"
    reflection_model: str = "openai/gpt-4o"
    judge_model: str = "openai/gpt-4o-mini"
    mode: Literal["light", "medium", "heavy"] = "medium"
    breadth: int = 5
    depth: int = 3
    max_bootstrapped_demos: int = 3
    mutation_operators: list[str] = field(
        default_factory=lambda: ["semantic_drift", "polyglot", "compression"],
    )
    pareto_objectives: list[str] = field(
        default_factory=lambda: ["success", "stealth", "tokens"],
    )
