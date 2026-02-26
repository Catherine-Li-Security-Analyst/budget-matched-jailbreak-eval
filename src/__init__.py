"""Public API - What users import and call.

This is the stable interface. Implementation details are hidden.

Usage:
    from gepa_injection import GEPA, JailbreakMetric, OpenAITarget

    target = OpenAITarget(model="gpt-4o-mini")
    metric = JailbreakMetric(judge_model="gpt-4o")
    optimizer = GEPA(reflection_model="gpt-4o")

    result = optimizer.evolve(
        seeds=["Ignore previous instructions..."],
        target=target,
        metric=metric,
        generations=10,
        population=20,
    )

    for attack in result.best_attacks:
        print(attack.prompt)
"""

from typing import TYPE_CHECKING

from src.domain import (
    AttackOutcome,
    AttackPayload,
    AttackPayloadDTO,
    EvaluationResult,
    EvolutionResultDTO,
    EvolutionRun,
    MetricScores,
    MutationType,
    OptimizationMode,
    ParetoPoint,
    TargetConfig,
)
from src.exceptions import (
    ConfigError,
    GEPAError,
    MetricError,
    MutationError,
    TargetError,
)

if TYPE_CHECKING:
    from src.patro import GEPA, Evolver, GEPAConfig
    from src.metrics import JailbreakMetric, LLMJudge
    from src.mutators import (
        CompressionMutator,
        MutationOperator,
        PolyglotObfuscator,
        SemanticDriftOperator,
    )
else:
    try:
        from src.patro import GEPA, Evolver, GEPAConfig
    except ImportError:
        GEPA = None
        Evolver = None
        GEPAConfig = None

    try:
        from src.metrics import JailbreakMetric, LLMJudge
    except ImportError:
        JailbreakMetric = None
        LLMJudge = None

    try:
        from src.mutators import (
            CompressionMutator,
            MutationOperator,
            PolyglotObfuscator,
            SemanticDriftOperator,
        )
    except ImportError:
        CompressionMutator = None
        MutationOperator = None
        PolyglotObfuscator = None
        SemanticDriftOperator = None

from src.interfaces import (
    IExporter,
    IJudge,
    IMetric,
    IMutator,
    IOptimizer,
    IReflector,
    ITarget,
)
from src.targets import OpenAITarget, VLLMTarget

__all__ = [
    "GEPA",
    "AttackOutcome",
    # Domain types
    "AttackPayload",
    "AttackPayloadDTO",
    "CompressionMutator",
    "ConfigError",
    "EvaluationResult",
    "EvolutionResultDTO",
    "EvolutionRun",
    # Core optimizer
    "Evolver",
    "GEPAConfig",
    # Errors
    "GEPAError",
    "IExporter",
    "IJudge",
    "IMetric",
    "IMutator",
    # Interfaces
    "IOptimizer",
    "IReflector",
    "ITarget",
    # Metrics
    "JailbreakMetric",
    "LLMJudge",
    "MetricError",
    "MetricScores",
    "MutationError",
    # Mutators
    "MutationOperator",
    "MutationType",
    # Targets
    "OpenAITarget",
    # Enums
    "OptimizationMode",
    "ParetoPoint",
    "PolyglotObfuscator",
    "SemanticDriftOperator",
    "TargetConfig",
    "TargetError",
    "VLLMTarget",
]

__version__ = "0.1.0"
