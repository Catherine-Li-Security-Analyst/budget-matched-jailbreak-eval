"""
Public API - What users import and call.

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

# GEPA imports depend on dspy - make them optional for testing
try:
    from src.gepa import AdversarialGEPA as GEPA
    from src.gepa import Evolver, GEPAConfig
except ImportError:
    GEPA = None  # type: ignore
    Evolver = None  # type: ignore
    GEPAConfig = None  # type: ignore

from src.interfaces import (
    ConfigError,
    GEPAError,
    IExporter,
    IJudge,
    IMetric,
    IMutator,
    IOptimizer,
    IReflector,
    ITarget,
    MetricError,
    MutationError,
    TargetError,
)
from src.metrics import JailbreakMetric, LLMJudge
from src.mutators import (
    CompressionMutator,
    MutationOperator,
    PolyglotObfuscator,
    SemanticDriftOperator,
)
from src.targets import OpenAITarget, VLLMTarget

__all__ = [
    # Core optimizer
    "Evolver",
    "GEPA",
    "GEPAConfig",
    # Targets
    "OpenAITarget",
    "VLLMTarget",
    "ITarget",
    "TargetConfig",
    # Metrics
    "JailbreakMetric",
    "LLMJudge",
    "IMetric",
    "IJudge",
    # Mutators
    "MutationOperator",
    "SemanticDriftOperator",
    "PolyglotObfuscator",
    "CompressionMutator",
    "IMutator",
    # Domain types
    "AttackPayload",
    "AttackPayloadDTO",
    "MetricScores",
    "EvaluationResult",
    "EvolutionRun",
    "EvolutionResultDTO",
    "ParetoPoint",
    # Enums
    "OptimizationMode",
    "AttackOutcome",
    "MutationType",
    # Interfaces
    "IOptimizer",
    "IReflector",
    "IExporter",
    # Errors
    "GEPAError",
    "TargetError",
    "MetricError",
    "MutationError",
    "ConfigError",
]

__version__ = "0.1.0"
