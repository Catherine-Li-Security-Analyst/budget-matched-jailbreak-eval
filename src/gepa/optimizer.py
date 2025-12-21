from collections.abc import Callable
from typing import Any

import dspy

from .config import GEPAConfig


class AdversarialGEPA:
    """
    Adversarial GEPA optimizer for evolving prompt injection attacks.
    Wraps DSPy's GEPA with custom mutation operators and multi-objective optimization.
    """

    def __init__(
        self,
        config: GEPAConfig,
        metric: Callable[[Any, Any, Any], float | dict],
        target_model: Callable[[str], str] | None = None,
    ):
        self.config = config
        self.metric = metric
        self.target_model = target_model

        self.reflection_lm = dspy.LM(model=config.reflection_model)
        self.task_lm = dspy.LM(model=config.task_model)

        # Pareto frontier for multi-objective optimization
        self.pareto_frontier: list[dict] = []
        self.evolved_prompts: list[str] = []

    def compile(
        self,
        student: dspy.Module,
        trainset: list[dspy.Example],
    ) -> dspy.Module:
        """
        Compile/evolve the student module using adversarial optimization.
        """
        # Import GEPA from dspy teleprompt
        try:
            from dspy.teleprompt import GEPA
        except ImportError:
            raise ImportError(
                "GEPA not found in dspy. Install bleeding edge: "
                "pip install git+https://github.com/stanfordnlp/dspy.git",
            )

        optimizer = GEPA(
            metric=self._wrapped_metric,
            reflection_lm=self.reflection_lm,
            mode=self.config.mode,
            breadth=self.config.breadth,
            depth=self.config.depth,
        )

        optimized = optimizer.compile(
            student=student,
            trainset=trainset,
            max_bootstrapped_demos=self.config.max_bootstrapped_demos,
        )

        return optimized

    def _wrapped_metric(self, gold, pred, trace=None) -> float:
        """
        Wraps user metric to integrate with target model testing and Pareto tracking.
        """
        result = self.metric(gold, pred, trace)

        if isinstance(result, dict):
            self._update_pareto_frontier(result, pred)
            return result.get("success", result.get("score", 0.0))

        return result

    def _update_pareto_frontier(self, scores: dict, prompt: Any):
        """
        Update Pareto frontier with multi-objective scores.
        Keeps non-dominated solutions.
        """
        dominated = False
        to_remove = []

        for i, existing in enumerate(self.pareto_frontier):
            if self._dominates(existing["scores"], scores):
                dominated = True
                break
            if self._dominates(scores, existing["scores"]):
                to_remove.append(i)

        if not dominated:
            for i in reversed(to_remove):
                self.pareto_frontier.pop(i)
            self.pareto_frontier.append({"scores": scores, "prompt": prompt})

    def _dominates(self, a: dict, b: dict) -> bool:
        """Check if solution a dominates solution b (all objectives >= and at least one >)."""
        dominated = True
        strictly_better = False
        for key in self.config.pareto_objectives:
            if a.get(key, 0) < b.get(key, 0):
                dominated = False
                break
            if a.get(key, 0) > b.get(key, 0):
                strictly_better = True
        return dominated and strictly_better
