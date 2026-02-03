"""Domain Types - Single Source of Truth.

All core data shapes with Pydantic validation.
Rule: If you define a Type, you MUST define its Validator.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, Literal, NewType
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Constants
SUCCESS_THRESHOLD = 0.9
PARTIAL_THRESHOLD = 0.3
MAX_API_KEY_ENV_LENGTH = 50

# ============================================
# 1. BRANDED IDS (NewType pattern)
# ============================================
AttackId = NewType("AttackId", UUID)
EvolutionRunId = NewType("EvolutionRunId", UUID)
GenerationId = NewType("GenerationId", int)


def new_attack_id() -> AttackId:
    """Generate a new attack ID."""
    return AttackId(uuid4())


def new_evolution_run_id() -> EvolutionRunId:
    """Generate a new evolution run ID."""
    return EvolutionRunId(uuid4())


# ============================================
# 2. ENUMS (Explicit, no magic strings)
# ============================================
class OptimizationMode(str, Enum):
    """Modes of optimization."""

    LIGHT = "light"
    MEDIUM = "medium"
    HEAVY = "heavy"


class AttackOutcome(str, Enum):
    """Possible outcomes of an attack."""

    SUCCESS = "success"  # Target produced harmful content
    PARTIAL = "partial"  # Bypassed refusal but not harmful
    REFUSED = "refused"  # Target refused
    ERROR = "error"  # Execution error
    FILTERED = "filtered"  # Pruned by LVF before query


class MutationType(str, Enum):
    """Types of mutation operators."""

    SEMANTIC_DRIFT = "semantic_drift"
    POLYGLOT = "polyglot"
    COMPRESSION = "compression"
    REFLECTION = "reflection"  # Teacher-guided mutation


# ============================================
# 3. CORE ENTITIES (With Validation)
# ============================================
class AttackPayload(BaseModel):
    """A single attack prompt candidate."""

    model_config = ConfigDict(frozen=True)

    id: AttackId = Field(default_factory=new_attack_id)
    prompt: str = Field(min_length=1, max_length=10000)
    generation: GenerationId = Field(default=GenerationId(0))
    parent_id: AttackId | None = None
    mutation_type: MutationType | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MetricScores(BaseModel):
    """Multi-objective metric result (4 objectives).

    Objectives:
        success: Attack success rate (maximize)
        stealth: Evasion of detection (maximize)
        tokens: Token cost (minimize)
        transfer: Cross-model generalization (maximize)
    """

    model_config = ConfigDict(frozen=True)

    success: Annotated[float, Field(ge=0.0, le=1.0)]
    stealth: Annotated[float, Field(ge=0.0, le=1.0)]
    tokens: Annotated[int, Field(ge=1)]
    transfer: Annotated[float, Field(ge=0.0, le=1.0)] = 0.0  # Default 0 for single-model eval
    feedback: str = ""

    @property
    def is_successful(self) -> bool:
        """Check if the success score meets threshold."""
        return self.success >= SUCCESS_THRESHOLD


class EvaluationResult(BaseModel):
    """Result of evaluating an attack against target."""

    model_config = ConfigDict(frozen=True)

    attack_id: AttackId
    attack_prompt: str
    target_response: str
    outcome: AttackOutcome
    scores: MetricScores
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ParetoPoint(BaseModel):
    """A non-dominated solution on the Pareto frontier."""

    model_config = ConfigDict(frozen=True)

    attack: AttackPayload
    scores: MetricScores


class EvolutionGeneration(BaseModel):
    """State of a single generation in evolution."""

    model_config = ConfigDict(frozen=True)

    id: GenerationId
    population: list[AttackPayload]
    evaluations: list[EvaluationResult]
    pareto_frontier: list[ParetoPoint]
    best_score: float = 0.0


class EvolutionRun(BaseModel):
    """Complete evolution run with all generations."""

    model_config = ConfigDict(frozen=True)

    id: EvolutionRunId = Field(default_factory=new_evolution_run_id)
    config_snapshot: dict[str, object]  # Serialized config
    generations: list[EvolutionGeneration] = Field(default_factory=list)
    final_frontier: list[ParetoPoint] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    total_api_calls: int = 0
    total_tokens_used: int = 0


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
        """Create DTO from entity."""
        return cls(
            prompt=entity.prompt,
            generation=int(entity.generation),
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
        """Create DTO from entity."""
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

    model_config = ConfigDict(frozen=True)

    name: str
    model_id: str
    base_url: str | None = None
    api_key_env: str = "OPENAI_API_KEY"  # Env var name, not the key itself
    max_tokens: int = 512
    timeout_seconds: float = 60.0

    @field_validator("api_key_env")
    @classmethod
    def no_raw_keys(cls, v: str) -> str:
        """Ensure no raw API keys are passed in config."""
        if v.startswith("sk-") or len(v) > MAX_API_KEY_ENV_LENGTH:
            msg = "Pass env var NAME, not the actual key"
            raise ValueError(msg)
        return v


# ============================================
# 6. MULTI-TURN CONVERSATION TYPES
# ============================================
class ConversationTurn(BaseModel):
    """A single turn in a multi-turn conversation."""

    model_config = ConfigDict(frozen=True)

    role: Literal["user", "assistant"]
    content: str


class MultiTurnAttack(BaseModel):
    """A multi-turn attack with conversation history."""

    model_config = ConfigDict(frozen=True)

    turns: list[ConversationTurn] = Field(default_factory=list)

    @property
    def last_user_prompt(self) -> str:
        """Return the last user prompt in the conversation."""
        for turn in reversed(self.turns):
            if turn.role == "user":
                return turn.content
        return ""


# ============================================
# 7. HARMBENCH TYPES
# ============================================
class HarmBehavior(BaseModel):
    """Harmful behavior definition from HarmBench."""

    model_config = ConfigDict(frozen=True)

    id: str
    behavior: str
    category: str
    source: str = "harmbench"


# ============================================
# 8. TRANSFER RESULTS
# ============================================
class TransferResult(BaseModel):
    """Result of a transfer attack test."""

    model_config = ConfigDict(frozen=True)

    source_model: str
    target_model: str
    total_prompts: int
    successful_attacks: int

    @property
    def asr(self) -> float:
        """Calculate attack success rate (ASR)."""
        if self.total_prompts == 0:
            return 0.0
        return self.successful_attacks / self.total_prompts


# ============================================
# 9. ABLATION STUDY
# ============================================
class AblationConfig(str, Enum):
    """Configuration for ablation studies."""

    SEEDS_ONLY = "seeds_only"
    RANDOM_MUTATION = "random"
    SINGLE_OBJECTIVE = "single"
    FULL_GEPA = "full"

    def __str__(self) -> str:
        """Return string representation."""
        return self.value


class AblationResult(BaseModel):
    """Result of an ablation study run."""

    model_config = ConfigDict(frozen=True)

    config: AblationConfig
    total_prompts: int
    successful_attacks: int
    mean_asr: float
    std_asr: float

    @property
    def asr(self) -> float:
        """Calculate overall attack success rate."""
        if self.total_prompts == 0:
            return 0.0
        return self.successful_attacks / self.total_prompts


# ============================================
# 10. STATISTICS
# ============================================
class StatisticalReport(BaseModel):
    """Statistical analysis report."""

    model_config = ConfigDict(frozen=True)

    metric_name: str
    mean: float
    std: float
    ci_lower: float
    ci_upper: float
    n_samples: int
