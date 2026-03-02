"""GEPA optimizer for evolving prompt injection attacks."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from src.patro.evolver import Evolver
from src.interfaces import IOptimizer

if TYPE_CHECKING:
    from collections.abc import Sequence

    import dspy as dspy_types

    from src.domain import EvolutionRun, ParetoPoint
    from src.patro.config import GEPAConfig
    from src.interfaces import IMetric, IReflector, ITarget


# Dynamic import logic for DSPy optimizer
DspyOptimizer: Any = None

try:
    import dspy
except ImportError:
    dspy = None


if dspy:
    try:
        from dspy.teleprompt import GEPA as GEPA_OPTIMIZER

        DspyOptimizer = GEPA_OPTIMIZER
    except ImportError:
        try:
            from dspy.teleprompt import MIPROv2 as _MiproOptimizer

            DspyOptimizer = _MiproOptimizer
        except ImportError:
            try:
                from dspy.teleprompt import BootstrapFewShot as _BootstrapOptimizer

                DspyOptimizer = _BootstrapOptimizer
            except ImportError:
                DspyOptimizer = None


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
        if dspy:
            self.reflection_lm = dspy.LM(model=config.reflection_model)
        else:
            self.reflection_lm = None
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
        student: dspy_types.Module,
        trainset: Sequence[dspy_types.Example],
    ) -> dspy_types.Module:
        """Compile the student module using DSPy optimizers."""
        if not DspyOptimizer:
            msg = "No suitable DSPy optimizer found (GEPA/MIPROv2)"
            raise ImportError(msg)

        # Use kwargs to avoid signature mismatch errors in some DSPy versions
        kwargs: dict[str, Any] = {
            "metric": self._wrapped_metric,
        }

        # reflection_lm is supported by COPRO/MIPRO
        if (
            hasattr(DspyOptimizer, "__init__")
            and "reflection_lm" in DspyOptimizer.__init__.__code__.co_varnames
        ):
            kwargs["reflection_lm"] = self.reflection_lm

        # Initialize the underlying DSPy optimizer
        optimizer = DspyOptimizer(**kwargs)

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
        _gold: dspy_types.Example,
        _pred: dspy_types.Example,
        _trace: object = None,
    ) -> float:
        """Wrap user metric for DSPy compatibility (placeholder)."""
        return 0.0
