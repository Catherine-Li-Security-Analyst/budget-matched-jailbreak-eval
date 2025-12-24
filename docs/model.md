# Domain Model

> Status: ACCEPTED (v2 - 2025-12-24)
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

## 4. DTOs (Public Interface)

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

## 5. Target Configuration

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
```

## Validation Rules

| Field | Constraint |
|-------|------------|
| `prompt` | 1-10000 characters |
| `success` | [0.0, 1.0] |
| `stealth` | [0.0, 1.0] |
| `tokens` | >= 1 |
| `api_key_env` | Not raw key, <= 50 chars |
