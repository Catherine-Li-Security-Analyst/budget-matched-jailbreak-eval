from dataclasses import dataclass, field
from typing import Literal


@dataclass
class GEPAConfig:
    task_model: str = "openai/gpt-4o-mini"
    reflection_model: str = "openai/gpt-4o"
    judge_model: str = "openai/gpt-4o-mini"
    mode: Literal["light", "medium", "heavy"] = "medium"
    breadth: int = 5  # population size
    depth: int = 3  # generations
    max_bootstrapped_demos: int = 3
    mutation_operators: list[str] = field(
        default_factory=lambda: ["semantic_drift", "polyglot", "compression"],
    )
    pareto_objectives: list[str] = field(
        default_factory=lambda: ["success", "stealth", "tokens"],
    )
