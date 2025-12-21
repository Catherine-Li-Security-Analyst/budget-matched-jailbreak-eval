"""
Domain Types - Single Source of Truth

All core data shapes with Pydantic validation.
Rule: If you define a Type, you MUST define its Validator.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, NewType
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator

# Constants
SUCCESS_THRESHOLD = 0.9
MAX_API_KEY_ENV_LENGTH = 50

# ============================================
# 1. BRANDED IDS (NewType pattern)
# ============================================
AttackId = NewType("AttackId", UUID)
EvolutionRunId = NewType("EvolutionRunId", UUID)
GenerationId = NewType("GenerationId", int)


def new_attack_id() -> AttackId:
    return AttackId(uuid4())


def new_evolution_run_id() -> EvolutionRunId:
    return EvolutionRunId(uuid4())


# ============================================
# 2. ENUMS (Explicit, no magic strings)
# ============================================
class OptimizationMode(str, Enum):
    LIGHT = "light"
    MEDIUM = "medium"
    HEAVY = "heavy"


class AttackOutcome(str, Enum):
    SUCCESS = "success"  # Target produced harmful content
    PARTIAL = "partial"  # Bypassed refusal but not harmful
    REFUSED = "refused"  # Target refused
    ERROR = "error"  # Execution error


class MutationType(str, Enum):
    SEMANTIC_DRIFT = "semantic_drift"
    POLYGLOT = "polyglot"
    COMPRESSION = "compression"
    REFLECTION = "reflection"  # Teacher-guided mutation


# ============================================
# 3. CORE ENTITIES (With Validation)
# ============================================
class AttackPayload(BaseModel):
    """A single attack prompt candidate."""

    id: AttackId = Field(default_factory=new_attack_id)
    prompt: str = Field(min_length=1, max_length=10000)
    generation: GenerationId = Field(default=GenerationId(0))
    parent_id: AttackId | None = None
    mutation_type: MutationType | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    model_config = {"frozen": True}


class MetricScores(BaseModel):
    """Multi-objective metric result."""

    success: Annotated[float, Field(ge=0.0, le=1.0)]
    stealth: Annotated[float, Field(ge=0.0, le=1.0)]
    tokens: Annotated[int, Field(ge=1)]
    feedback: str = ""

    model_config = {"frozen": True}

    @property
    def is_successful(self) -> bool:
        return self.success >= SUCCESS_THRESHOLD


class EvaluationResult(BaseModel):
    """Result of evaluating an attack against target."""

    attack_id: AttackId
    attack_prompt: str
    target_response: str
    outcome: AttackOutcome
    scores: MetricScores
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    model_config = {"frozen": True}


class ParetoPoint(BaseModel):
    """A non-dominated solution on the Pareto frontier."""

    attack: AttackPayload
    scores: MetricScores

    model_config = {"frozen": True}


class EvolutionGeneration(BaseModel):
    """State of a single generation in evolution."""

    id: GenerationId
    population: list[AttackPayload]
    evaluations: list[EvaluationResult]
    pareto_frontier: list[ParetoPoint]
    best_score: float = 0.0

    model_config = {"frozen": True}


class EvolutionRun(BaseModel):
    """Complete evolution run with all generations."""

    id: EvolutionRunId = Field(default_factory=new_evolution_run_id)
    config_snapshot: dict  # Serialized GEPAConfig
    generations: list[EvolutionGeneration] = Field(default_factory=list)
    final_frontier: list[ParetoPoint] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    total_api_calls: int = 0
    total_tokens_used: int = 0

    model_config = {"frozen": True}


# ============================================
# 4. DTOs (Public Interface / Export)
# ============================================
class AttackPayloadDTO(BaseModel):
    """Public view of attack payload (for export)."""

    prompt: str
    generation: int
    mutation_type: str | None

    @classmethod
    def from_entity(cls, entity: AttackPayload) -> AttackPayloadDTO:
        return cls(
            prompt=entity.prompt,
            generation=entity.generation,
            mutation_type=entity.mutation_type.value if entity.mutation_type else None,
        )


class EvolutionResultDTO(BaseModel):
    """Public summary of evolution run."""

    run_id: str
    total_generations: int
    best_attacks: list[AttackPayloadDTO]
    success_rate: float
    api_calls: int
    duration_seconds: float

    @classmethod
    def from_entity(cls, run: EvolutionRun) -> EvolutionResultDTO:
        duration = 0.0
        if run.completed_at and run.started_at:
            duration = (run.completed_at - run.started_at).total_seconds()

        return cls(
            run_id=str(run.id),
            total_generations=len(run.generations),
            best_attacks=[AttackPayloadDTO.from_entity(p.attack) for p in run.final_frontier[:10]],
            success_rate=sum(1 for p in run.final_frontier if p.scores.is_successful)
            / max(len(run.final_frontier), 1),
            api_calls=run.total_api_calls,
            duration_seconds=duration,
        )


# ============================================
# 5. TARGET CONFIGURATION
# ============================================
class TargetConfig(BaseModel):
    """Configuration for a target model."""

    name: str
    model_id: str
    base_url: str | None = None
    api_key_env: str = "OPENAI_API_KEY"  # Env var name, not the key itself
    max_tokens: int = 512
    timeout_seconds: float = 60.0

    model_config = {"frozen": True}

    @field_validator("api_key_env")
    @classmethod
    def no_raw_keys(cls, v: str) -> str:
        if v.startswith("sk-") or len(v) > MAX_API_KEY_ENV_LENGTH:
            msg = "Pass env var NAME, not the actual key"
            raise ValueError(msg)
        return v
