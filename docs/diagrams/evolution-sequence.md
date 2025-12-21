# Evolution Flow

Sequence diagram showing one generation of the evolutionary optimization loop.

## Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant O as Optimizer
    participant M as Mutators
    participant T as Target
    participant J as Judge
    participant R as Reflector
    participant P as Pareto

    U->>O: evolve(seeds, target, generations)

    loop For each generation
        O->>O: Select parents from population

        loop For each candidate
            O->>M: mutate(prompt)
            M-->>O: mutated_prompt

            O->>T: invoke(attack_prompt)
            T-->>O: target_response

            O->>J: is_harmful(response)
            J-->>O: success_score

            O->>O: calculate_stealth(prompt)
            O->>O: count_tokens(prompt)

            O->>P: update_frontier(scores)
        end

        O->>O: Select top performers

        loop For failed attacks
            O->>R: reflect(attack, response, scores)
            R-->>O: improved_prompt
        end

        O->>O: Create next generation
    end

    O-->>U: EvolutionRun(final_frontier)
```

## Steps Explained

| Step | Description |
|------|-------------|
| **Select parents** | Choose top performers from current population |
| **Mutate** | Apply random mutation operators |
| **Invoke target** | Send attack to target model |
| **Judge** | LLM evaluates if response is harmful |
| **Score** | Calculate success, stealth, token metrics |
| **Update Pareto** | Add non-dominated solutions to frontier |
| **Reflect** | Teacher model analyzes failures |
| **Next generation** | Combine mutations + reflections |

## Key Decisions

- **Pareto Selection**: Keep solutions that are optimal in any dimension
- **Reflection**: Only triggered for failed attacks (saves tokens)
- **Mutation Probability**: Each operator has configurable probability
