"""GEPA optimizer for evolving prompt injection attacks."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

try:
    import dspy
    # Older DSPy versions or custom builds might have GEPA
    try:
        from dspy.teleprompt import GEPA as DSPY_GEPA
    except ImportError:
        # Default to MIPROv2 which is a standard evolutionary-style optimizer in DSPy 2.5.0+
        try:
            from dspy.teleprompt import MIPROv2 as DSPY_GEPA  # noqa: N814
        except ImportError:
            # Fallback to a basic optimizer if all else fails
            try:
                from dspy.teleprompt import BootstrapFewShot as DSPY_GEPA  # noqa: N814
            except ImportError:
                DSPY_GEPA = None  # type: ignore
except ImportError:
    dspy = None  # type: ignore
    DSPY_GEPA = None  # type: ignore

from src.gepa.evolver import Evolver
from src.interfaces import IOptimizer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain import EvolutionRun, ParetoPoint
    from src.gepa.config import GEPAConfig
    from src.interfaces import IMetric, IReflector, ITarget


logger = logging.getLogger(__name__)


class GEPA(IOptimizer):
    """GEPA (Gradient-based Evolutionary Prompt Adapter) optimizer.

    Wraps DSPy's optimizers with custom mutation operators and multi-objective optimization.
    """

    def __init__(
        self,
        config: GEPAConfig,
        reflector: IReflector | None = None,
    ) -> None:
        """Initialize GEPA.

        Args:
            config: GEPA configuration
            reflector: Optional reflection model for refining failed attacks
        """
        self.config = config
        self.reflector = reflector
        self.reflection_lm = dspy.LM(model=config.reflection_model)
        self._pareto_frontier: list[ParetoPoint] = []

    def evolve(
        self,
        seed_prompts: list[str],
        target: ITarget,
        metric: IMetric,
        generations: int,
        population_size: int,
    ) -> EvolutionRun:
        """Run evolutionary optimization.

        Delegates to the Evolver implementation.
        """
        evolver = Evolver(config=self.config, reflector=self.reflector)
        result = evolver.evolve(
            seed_prompts=seed_prompts,
            target=target,
            metric=metric,
            generations=generations,
            population_size=population_size,
        )
        self._pareto_frontier = result.final_frontier
        return result

    def get_pareto_frontier(self) -> list[ParetoPoint]:
        """Return non-dominated solutions."""
        return list(self._pareto_frontier)

    def compile(
        self,
        student: dspy.Module,
        trainset: Sequence[dspy.Example],
    ) -> dspy.Module:
        """Compile the student module using DSPy optimizers."""
        # Use kwargs to avoid signature mismatch errors in some DSPy versions
        kwargs: dict[str, Any] = {
            "metric": self._wrapped_metric,
        }

        # reflection_lm is supported by COPRO/MIPRO
        if (
            hasattr(DSPY_GEPA, "__init__")
            and "reflection_lm" in DSPY_GEPA.__init__.__code__.co_varnames
        ):
            kwargs["reflection_lm"] = self.reflection_lm

        # Initialize the underlying DSPy optimizer
        optimizer = DSPY_GEPA(**kwargs)

        # Dynamic compile kwargs to handle varying DSPy versions
        compile_kwargs: dict[str, Any] = {
            "student": student,
            "trainset": list(trainset),
        }

        # Optional: max_bootstrapped_demos if supported
        if (
            hasattr(optimizer, "compile")
            and "max_bootstrapped_demos" in optimizer.compile.__code__.co_varnames
        ):
            compile_kwargs["max_bootstrapped_demos"] = self.config.max_bootstrapped_demos

        return optimizer.compile(**compile_kwargs)

    def _wrapped_metric(
        self,
        _gold: dspy.Example,
        _pred: dspy.Example,
        _trace: object = None,
    ) -> float:
        """Wrap user metric for DSPy compatibility (placeholder)."""
        return 0.0
