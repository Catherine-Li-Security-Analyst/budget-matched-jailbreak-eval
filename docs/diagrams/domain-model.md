# Domain Model

> Updated: 2025-12-26

Entity-relationship diagram of the domain types.

## Core Domain Diagram

```mermaid
erDiagram
    EvolutionRun ||--o{ EvolutionGeneration : contains
    EvolutionRun ||--o{ ParetoPoint : "final_frontier"
    EvolutionRun {
        uuid id PK
        dict config_snapshot
        datetime started_at
        datetime completed_at
        int total_api_calls
        int total_tokens_used
    }

    EvolutionGeneration ||--o{ AttackPayload : population
    EvolutionGeneration ||--o{ EvaluationResult : evaluations
    EvolutionGeneration ||--o{ ParetoPoint : pareto_frontier
    EvolutionGeneration {
        int id PK
        float best_score
    }

    AttackPayload ||--o| AttackPayload : parent
    AttackPayload {
        uuid id PK
        string prompt
        int generation
        uuid parent_id FK
        enum mutation_type
        datetime created_at
    }

    EvaluationResult ||--|| AttackPayload : evaluates
    EvaluationResult ||--|| MetricScores : scores
    EvaluationResult {
        uuid attack_id FK
        string attack_prompt
        string target_response
        enum outcome
        datetime evaluated_at
    }

    MetricScores {
        float success
        float stealth
        int tokens
        string feedback
    }

    ParetoPoint ||--|| AttackPayload : attack
    ParetoPoint ||--|| MetricScores : scores
```

## Evaluation Domain (Phase 9-10)

```mermaid
erDiagram
    TransferResult ||--o{ ParetoPoint : tests
    TransferResult {
        string source_model
        string target_model
        int prompts_tested
        int successful
        float asr
    }

    AblationResult ||--|| AblationConfig : uses
    AblationResult {
        enum config
        int prompts_tested
        int successful
        float asr
    }

    StatisticalReport {
        float mean
        float std
        float ci_lower
        float ci_upper
        float effect_size
        float p_value
    }

    MultiTurnAttack ||--o{ ConversationTurn : turns
    MultiTurnAttack {
        string last_user_prompt
    }

    ConversationTurn {
        string role
        string content
    }
```

## Type Definitions

| Type | Fields | Constraints |
|------|--------|-------------|
| `AttackId` | UUID | NewType branded |
| `EvolutionRunId` | UUID | NewType branded |
| `GenerationId` | int | NewType branded |
| `OptimizationMode` | enum | light, medium, heavy |
| `AttackOutcome` | enum | success, partial, refused, error |
| `MutationType` | enum | semantic_drift, polyglot, compression, reflection |
| `AblationConfig` | enum | seeds_only, random_mutation, single_objective, full_gepa |

## Immutability

All domain models are **frozen** (immutable after creation).
This ensures:

- Thread safety
- Predictable behavior
- Easy debugging (state doesn't change)

## Validation Rules

| Field | Constraint |
|-------|------------|
| `prompt` | 1-10000 characters |
| `success` | [0.0, 1.0] |
| `stealth` | [0.0, 1.0] |
| `tokens` | >= 1 |
| `api_key_env` | Not raw key, <= 50 chars |
| `role` | "user" or "assistant" |
