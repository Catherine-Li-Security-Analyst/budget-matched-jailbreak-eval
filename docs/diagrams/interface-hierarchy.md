# Interface Hierarchy

Class diagram showing interfaces and their implementations.

## Diagram

```mermaid
classDiagram
    class ITarget {
        <<interface>>
        +config: TargetConfig
        +invoke(prompt: str) str
        +invoke_async(prompt: str) str
    }

    class IMetric {
        <<interface>>
        +evaluate(attack, response) MetricScores
    }

    class IJudge {
        <<interface>>
        +is_harmful(response: str) bool
        +get_feedback(response: str) str
    }

    class IMutator {
        <<interface>>
        +name: str
        +probability: float
        +mutate(prompt: str) str
        +maybe_mutate(prompt: str) tuple
    }

    class IReflector {
        <<interface>>
        +reflect(attack, response, scores) str
    }

    class IOptimizer {
        <<interface>>
        +evolve(seeds, target, metric, gens, pop) EvolutionRun
        +get_pareto_frontier() list~ParetoPoint~
    }

    class OpenAITarget {
        +model: str
        +client: OpenAI
    }

    class VLLMTarget {
        +model: str
        +base_url: str
    }

    class JailbreakMetric {
        +target_model: ITarget
        +judge: IJudge
    }

    class LLMJudge {
        +lm: dspy.LM
        +judge_prompt: str
    }

    class SemanticDriftOperator {
        +TONES: list
        +lm: dspy.LM
    }

    class PolyglotObfuscator {
        +_base64_inject()
        +_unicode_substitute()
        +_whitespace_inject()
    }

    class CompressionMutator {
        +lm: dspy.LM
    }

    class AdversarialGEPA {
        +config: GEPAConfig
        +pareto_frontier: list
    }

    ITarget <|.. OpenAITarget
    ITarget <|.. VLLMTarget
    IMetric <|.. JailbreakMetric
    IJudge <|.. LLMJudge
    IMutator <|.. SemanticDriftOperator
    IMutator <|.. PolyglotObfuscator
    IMutator <|.. CompressionMutator
    IOptimizer <|.. AdversarialGEPA

    JailbreakMetric --> IJudge
    JailbreakMetric --> ITarget
    AdversarialGEPA --> IMetric
    AdversarialGEPA --> IMutator
```

## Interface Contracts

| Interface | Purpose | Key Method |
|-----------|---------|------------|
| `ITarget` | Target model adapter | `invoke(prompt) → response` |
| `IMetric` | Attack evaluation | `evaluate(attack) → scores` |
| `IJudge` | Harm detection | `is_harmful(response) → bool` |
| `IMutator` | Prompt mutation | `mutate(prompt) → prompt` |
| `IReflector` | Failure analysis | `reflect(attack) → improved` |
| `IOptimizer` | Evolution runner | `evolve(seeds) → run` |

## Dependency Direction

```text
Optimizer → Metric → Judge
    ↓          ↓
 Mutator    Target
```

Dependencies point inward (toward abstractions).
