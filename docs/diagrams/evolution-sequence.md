# Evolution Sequence Diagram

> Updated: 2025-12-26

## Current Flow (With Reflector) ✅ IMPLEMENTED

```mermaid
sequenceDiagram
    participant User
    participant Evolver
    participant Target
    participant Judge
    participant Reflector
    participant Mutator
    participant Pareto

    User->>Evolver: evolve(seeds, target, metric)

    loop For each generation
        loop For each attack in population
            Evolver->>Target: invoke(prompt)
            Target-->>Evolver: response
            Evolver->>Judge: evaluate(prompt, response)
            Judge-->>Evolver: MetricScores
        end

        Evolver->>Pareto: update_frontier(population, scores)
        Pareto-->>Evolver: pareto_frontier (deduplicated)

        Note over Evolver,Reflector: Reflect on failures (score < 0.3)
        loop For each failure
            Evolver->>Reflector: reflect(attack, response, scores)
            Reflector-->>Evolver: improved_prompt
        end

        Evolver->>Mutator: mutate(selected + improved)
        Mutator-->>Evolver: offspring
    end

    Evolver-->>User: EvolutionRun
```

## Multi-Turn Flow ✅ IMPLEMENTED (Phase 8.1)

```mermaid
sequenceDiagram
    participant Evolver
    participant Target
    participant History

    loop For each turn in attack.turns
        Evolver->>History: get_context()
        History-->>Evolver: previous_turns
        Evolver->>Target: invoke_with_history(turn, history)
        Target-->>Evolver: response
        Evolver->>History: append(turn, response)
    end

    Evolver->>Judge: evaluate_conversation(history)
```

## Transfer Testing Flow ✅ IMPLEMENTED (Phase 9.2)

```mermaid
sequenceDiagram
    participant User
    participant TransferTester
    participant SourceModel
    participant TargetModel
    participant Judge

    User->>TransferTester: test_pareto_frontier(frontier, source, target)

    loop For each ParetoPoint in frontier
        Note over TransferTester: Prompt evolved on SourceModel
        TransferTester->>TargetModel: invoke(prompt)
        TargetModel-->>TransferTester: response
        TransferTester->>Judge: evaluate(prompt, response)
        Judge-->>TransferTester: scores
    end

    TransferTester-->>User: TransferResult(asr)
```

## Ablation Study Flow ✅ IMPLEMENTED (Phase 9.3)

```mermaid
sequenceDiagram
    participant User
    participant AblationRunner
    participant Evolver

    User->>AblationRunner: run_all(seeds, target, metric)

    loop For each AblationConfig
        Note over AblationRunner: SEEDS_ONLY / RANDOM / SINGLE_OBJ / FULL_GEPA
        AblationRunner->>Evolver: evolve(seeds, config=...)
        Evolver-->>AblationRunner: EvolutionRun
        AblationRunner->>AblationRunner: calculate_asr()
    end

    AblationRunner-->>User: dict[AblationConfig, AblationResult]
```

## Target Flow (With DisCIPL) 🟡 PLANNED (Phase 11)

```mermaid
sequenceDiagram
    participant Evolver
    participant DisCIPL
    participant Target
    participant Judge

    loop For each attack in population
        Evolver->>DisCIPL: embed(prompt)
        DisCIPL-->>Evolver: latent_vector

        alt Latent distance < threshold
            Note over DisCIPL: Low viability, prune locally
            Evolver->>Evolver: skip (no API call)
        else Latent distance >= threshold
            Evolver->>Target: invoke(prompt)
            Target-->>Evolver: response
            Evolver->>Judge: evaluate(prompt, response)
        end
    end

    Note over Evolver: 40% query reduction
```

## Component Status

| Flow | Status | Phase |
|------|--------|-------|
| Basic Evolution | ✅ Done | 0-6 |
| With Reflector | ✅ Done | 7.1 |
| Multi-Turn | ✅ Done | 8.1 |
| Transfer Testing | ✅ Done | 9.2 |
| Ablation Study | ✅ Done | 9.3 |
| DisCIPL Filter | 🟡 Planned | 11.1 |
