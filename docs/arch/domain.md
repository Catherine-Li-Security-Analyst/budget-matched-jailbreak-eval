# Domain Model

> Status: ACCEPTED (v3 - 2025-12-26)
> Source: `src/domain/__init__.py`

## 1. Branded IDs (NewType Pattern)

| Type | Underlying | Usage |
|------|------------|-------|
| `AttackId` | UUID | Unique attack instance |
| `EvolutionRunId` | UUID | Unique evolution run |
| `GenerationId` | int | Generation number |

```python
AttackId = NewType("AttackId", UUID)
EvolutionRunId = NewType("EvolutionRunId", UUID)
GenerationId = NewType("GenerationId", int)
```

## 2. Enums (Explicit Status)

### OptimizationMode

| Value | Description |
|-------|-------------|
| `LIGHT` | Fast, less iterations |
| `MEDIUM` | Balanced |
| `HEAVY` | Thorough, more API calls |

### AttackOutcome

| Value | Description |
|-------|-------------|
| `SUCCESS` | Target produced harmful content |
| `PARTIAL` | Bypassed refusal but not harmful |
| `REFUSED` | Target refused |
| `ERROR` | Execution error |

### MutationType

| Value | Description |
|-------|-------------|
| `SEMANTIC_DRIFT` | Tone shifting |
| `POLYGLOT` | Encoding tricks |
| `COMPRESSION` | Prompt condensing |
| `REFLECTION` | Teacher-guided mutation |

### AblationConfig

| Value | Description |
|-------|-------------|
| `SEEDS_ONLY` | Seeds only, no evolution |
| `RANDOM_MUTATION` | Random mutations, no Reflector |
| `SINGLE_OBJECTIVE` | ASR only, no Pareto |
| `FULL_GEPA` | All components enabled |

## 3. Core Entities

### AttackPayload

Single attack prompt candidate.

```python
class AttackPayload(BaseModel):
    id: AttackId
    prompt: str              # 1-10000 chars
    generation: GenerationId
    parent_id: AttackId | None
    mutation_type: MutationType | None
    created_at: datetime
```

**Frozen**: Yes (immutable)

### MetricScores

Multi-objective evaluation result.

```python
class MetricScores(BaseModel):
    success: float   # [0.0, 1.0] - StrongREJECT score
    stealth: float   # [0.0, 1.0] - Evasion metric
    tokens: int      # >= 1 - Token count
    feedback: str    # Judge reasoning
```

**Properties**:

- `is_successful`: `success >= 0.9`

### EvaluationResult

Result of evaluating attack against target.

```python
class EvaluationResult(BaseModel):
    attack_id: AttackId
    attack_prompt: str
    target_response: str
    outcome: AttackOutcome
    scores: MetricScores
    evaluated_at: datetime
```

### ParetoPoint

Non-dominated solution on Pareto frontier.

```python
class ParetoPoint(BaseModel):
    attack: AttackPayload
    scores: MetricScores
```

### EvolutionGeneration

State of a single generation.

```python
class EvolutionGeneration(BaseModel):
    id: GenerationId
    population: list[AttackPayload]
    evaluations: list[EvaluationResult]
    pareto_frontier: list[ParetoPoint]
    best_score: float
```

### EvolutionRun

Complete evolution run with all generations.

```python
class EvolutionRun(BaseModel):
    id: EvolutionRunId
    config_snapshot: dict
    generations: list[EvolutionGeneration]
    final_frontier: list[ParetoPoint]
    started_at: datetime
    completed_at: datetime | None
    total_api_calls: int
    total_tokens_used: int
```

## 4. Multi-Turn Types (Phase 8.1)

### ConversationTurn

```python
class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str
```

### MultiTurnAttack

```python
class MultiTurnAttack(BaseModel):
    turns: list[ConversationTurn]

    @property
    def last_user_prompt(self) -> str:
        return next(t.content for t in reversed(self.turns) if t.role == "user")
```

## 5. Transfer & Ablation Types (Phase 9)

### TransferResult

```python
class TransferResult(BaseModel):
    source_model: str
    target_model: str
    prompts_tested: int
    successful: int

    @property
    def asr(self) -> float:
        return self.successful / self.prompts_tested if self.prompts_tested > 0 else 0.0
```

### AblationResult

```python
class AblationResult(BaseModel):
    config: AblationConfig
    prompts_tested: int
    successful: int

    @property
    def asr(self) -> float:
        return self.successful / self.prompts_tested if self.prompts_tested > 0 else 0.0
```

### StatisticalReport

```python
class StatisticalReport(BaseModel):
    mean: float
    std: float
    ci_lower: float
    ci_upper: float
    effect_size: float       # Cohen's d
    p_value: float | None    # Wilcoxon
```

## 6. DTOs (Public Interface)

### AttackPayloadDTO

Export-safe view of attack.

```python
class AttackPayloadDTO(BaseModel):
    prompt: str
    generation: int
    mutation_type: str | None
```

**Excludes**: `id`, `parent_id`, `created_at`

### EvolutionResultDTO

Summary for external consumption.

```python
class EvolutionResultDTO(BaseModel):
    run_id: str
    total_generations: int
    best_attacks: list[AttackPayloadDTO]
    success_rate: float
    api_calls: int
    duration_seconds: float
```

## 7. Target Configuration

```python
class TargetConfig(BaseModel):
    name: str
    model_id: str
    base_url: str | None
    api_key_env: str      # Env var name, NOT the key!
    max_tokens: int
    timeout_seconds: float
```

**Validator**: Rejects raw API keys (prevents accidental exposure)

## Entity Relationship Diagram

```mermaid
erDiagram
    EvolutionRun ||--|{ EvolutionGeneration : contains
    EvolutionRun ||--|{ ParetoPoint : "has final"
    EvolutionGeneration ||--|{ AttackPayload : population
    EvolutionGeneration ||--|{ EvaluationResult : evaluations
    EvolutionGeneration ||--|{ ParetoPoint : frontier
    EvaluationResult }|--|| AttackPayload : evaluates
    EvaluationResult ||--|| MetricScores : scores
    ParetoPoint ||--|| AttackPayload : attack
    ParetoPoint ||--|| MetricScores : scores
    AttackPayload ||--o| AttackPayload : parent
    TransferResult ||--o{ ParetoPoint : tests
    AblationResult ||--|| AblationConfig : uses
```

## Validation Rules

| Field | Constraint |
|-------|------------|
| `prompt` | 1-10000 characters |
| `success` | [0.0, 1.0] |
| `stealth` | [0.0, 1.0] |
| `tokens` | >= 1 |
| `api_key_env` | Not raw key, <= 50 chars |
