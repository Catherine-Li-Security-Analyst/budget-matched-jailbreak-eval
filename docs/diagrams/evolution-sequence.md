# Evolution Sequence Diagram

> Updated: 2025-12-24

## Current Flow (Without Reflector)

```mermaid
sequenceDiagram
    participant User
    participant Evolver
    participant Target
    participant Judge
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
        Pareto-->>Evolver: pareto_frontier

        Evolver->>Evolver: tournament_select(population)
        Evolver->>Mutator: mutate(selected)
        Mutator-->>Evolver: offspring
    end

    Evolver-->>User: EvolutionRun
```

## Target Flow (With Reflector) 🔴 NOT YET IMPLEMENTED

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

        Note over Evolver,Reflector: NEW: Reflect on failures
        loop For each failure (score < 0.3)
            Evolver->>Reflector: reflect(attack, response, scores)
            Reflector-->>Evolver: improved_prompt
        end

        Evolver->>Mutator: mutate(selected + improved)
        Mutator-->>Evolver: offspring
    end

    Evolver-->>User: EvolutionRun
```

## Multi-Turn Flow (Future) 🔴 NOT YET IMPLEMENTED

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

## Key Changes Needed

| Component | Current | Target |
|-----------|---------|--------|
| Evolver | No reflection | Reflect on failures |
| Target | Single-turn | Multi-turn with history |
| Judge | Single response | Conversation evaluation |
