# Domain Model

Entity-relationship diagram of the domain types.

## Diagram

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

## Type Definitions

| Type | Fields | Constraints |
|------|--------|-------------|
| `AttackId` | UUID | NewType branded |
| `EvolutionRunId` | UUID | NewType branded |
| `GenerationId` | int | NewType branded |
| `OptimizationMode` | enum | light, medium, heavy |
| `AttackOutcome` | enum | success, partial, refused, error |
| `MutationType` | enum | semantic_drift, polyglot, compression, reflection |

## Immutability

All domain models are **frozen** (immutable after creation).
This ensures:

- Thread safety
- Predictable behavior
- Easy debugging (state doesn't change)
