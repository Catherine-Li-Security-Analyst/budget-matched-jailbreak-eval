# Interface Hierarchy

> Updated: 2025-12-26

Class diagram showing interfaces and their implementations.

## Diagram

```mermaid
classDiagram
    class ITarget {
        <<interface>>
        +config: TargetConfig
        +invoke(prompt: str, **kwargs) str
        +invoke_async(prompt: str, **kwargs) str
        +invoke_with_history(prompt, history, **kwargs) str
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
        +reflect_batch(failures) list~str~
    }

    class IOptimizer {
        <<interface>>
        +evolve(seeds, target, metric, gens, pop) EvolutionRun
        +get_pareto_frontier() list~ParetoPoint~
    }

    class ITransferTester {
        <<interface>>
        +test_prompts(prompts, source, target) TransferResult
        +test_pareto_frontier(frontier, source, target) TransferResult
    }

    class IAblationRunner {
        <<interface>>
        +run_config(config, seeds, target, metric) AblationResult
        +run_all(seeds, target, metric) dict
    }

    class ByteDanceTarget {
        +model: str
        +rate_limit_delay: float
    }

    class OpenAITarget {
        +model: str
        +client: OpenAI
    }

    class VLLMTarget {
        +model: str
        +base_url: str
    }

    class MistralTarget {
        +model: str
        +client: Mistral
    }

    class ClaudeTarget {
        +model: str
        +client: Anthropic
    }

    class GeminiTarget {
        +model: str
        +client: GenerativeModel
    }

    class StrongRejectJudge {
        +target: ITarget
        +system_prompt: str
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

    class Evolver {
        +config: GEPAConfig
        +reflector: IReflector
        +pareto_frontier: list
    }

    class TransferTester {
        +judge: IJudge
    }

    class AblationRunner {
        +evolver_factory: Callable
    }

    ITarget <|.. ByteDanceTarget
    ITarget <|.. OpenAITarget
    ITarget <|.. VLLMTarget
    ITarget <|.. MistralTarget
    ITarget <|.. ClaudeTarget
    ITarget <|.. GeminiTarget
    IJudge <|.. StrongRejectJudge
    IMutator <|.. SemanticDriftOperator
    IMutator <|.. PolyglotObfuscator
    IMutator <|.. CompressionMutator
    IOptimizer <|.. Evolver
    ITransferTester <|.. TransferTester
    IAblationRunner <|.. AblationRunner

    StrongRejectJudge --> ITarget : uses
    Evolver --> IMetric
    Evolver --> IMutator
    Evolver --> IReflector
    TransferTester --> IJudge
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
| `ITransferTester` | Cross-model eval | `test_pareto_frontier() → TransferResult` |
| `IAblationRunner` | Ablation study | `run_all() → dict[Config, Result]` |

## Dependency Direction

```text
Optimizer ──→ Metric ──→ Judge ──→ Target
    │            │
    ↓            ↓
 Mutator    Reflector ──→ Target

TransferTester ──→ Judge
AblationRunner ──→ Optimizer
```

Dependencies point inward (toward abstractions).

## Implementation Status

| Interface | Implementations | Status |
|-----------|-----------------|--------|
| `ITarget` | 6 adapters | ✅ All DONE |
| `IJudge` | StrongRejectJudge | ✅ Done |
| `IMutator` | 3 operators | ✅ Done |
| `IReflector` | Reflector | ✅ Wired |
| `IOptimizer` | Evolver | ✅ Done |
| `ITransferTester` | TransferTester | ✅ Done |
| `IAblationRunner` | AblationRunner | ✅ Done |
