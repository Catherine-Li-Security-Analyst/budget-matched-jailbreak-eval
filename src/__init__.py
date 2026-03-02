"""Public API for the multi-strategy red-teaming framework.

Usage:
    from src import OpenAITarget, Evolver, GEPAConfig

    target = OpenAITarget(model="gpt-4o-mini")
    config = GEPAConfig(breadth=10, depth=5)
    evolver = Evolver(config=config)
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
    from src.metrics import JailbreakMetric, LLMJudge
    from src.mutators import (
        CompressionMutator,
        MutationOperator,
        PolyglotObfuscator,
        SemanticDriftOperator,
    )
    from src.patro import GEPA, Evolver, GEPAConfig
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
from src.targets import ByteAITarget, OpenAITarget, VLLMTarget

__all__ = [
    "GEPA",
    "AttackOutcome",
    "AttackPayload",
    "AttackPayloadDTO",
    "ByteAITarget",
    "CompressionMutator",
    "ConfigError",
    "EvaluationResult",
    "EvolutionResultDTO",
    "EvolutionRun",
    "Evolver",
    "GEPAConfig",
    "GEPAError",
    "IExporter",
    "IJudge",
    "IMetric",
    "IMutator",
    "IOptimizer",
    "IReflector",
    "ITarget",
    "JailbreakMetric",
    "LLMJudge",
    "MetricError",
    "MetricScores",
    "MutationError",
    "MutationOperator",
    "MutationType",
    "OpenAITarget",
    "OptimizationMode",
    "ParetoPoint",
    "PolyglotObfuscator",
    "SemanticDriftOperator",
    "TargetConfig",
    "TargetError",
    "VLLMTarget",
]

__version__ = "1.0.0"
