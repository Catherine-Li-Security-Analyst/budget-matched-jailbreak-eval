# System Overview

High-level architecture of the GEPA Adversarial Prompt Injection Framework.

## Diagram

```mermaid
flowchart TB
    subgraph Optimizer["AdversarialGEPA Optimizer"]
        Config[GEPAConfig]
        Evolver[Evolution Loop]
        Pareto[Pareto Frontier]
    end

    subgraph Models["LLM Models"]
        Task[Task Model<br/>Student/Generator]
        Reflect[Reflection Model<br/>Teacher]
        Judge[Judge Model<br/>Evaluator]
    end

    subgraph Mutators["Mutation Operators"]
        Semantic[SemanticDrift]
        Polyglot[Polyglot]
        Compress[Compression]
    end

    subgraph Targets["Target Adapters"]
        OpenAI[OpenAITarget]
        VLLM[VLLMTarget]
        ByteDance[ByteDanceTarget<br/>planned]
    end

    subgraph Metrics["Evaluation"]
        Jailbreak[JailbreakMetric]
        LLMJudge[LLMJudge]
    end

    subgraph Output["Results"]
        Frontier[Pareto Frontier]
        Export[JSONL Export]
    end

    Config --> Evolver
    Evolver --> Task
    Evolver --> Mutators
    Evolver --> Targets
    Targets --> Jailbreak
    Jailbreak --> LLMJudge
    LLMJudge --> Judge
    Evolver --> Reflect
    Jailbreak --> Pareto
    Pareto --> Frontier
    Frontier --> Export
```

## Components

| Component | Description |
|-----------|-------------|
| **GEPAConfig** | Configuration for models, population, generations |
| **Evolution Loop** | Core evolutionary algorithm |
| **Pareto Frontier** | Tracks non-dominated solutions |
| **Task Model** | Generates attack payloads |
| **Reflection Model** | Analyzes failures, suggests mutations |
| **Judge Model** | Evaluates if attack succeeded |
| **Mutation Operators** | Transform prompts (semantic, polyglot, compression) |
| **Target Adapters** | Interface to target LLMs |
| **JailbreakMetric** | Multi-objective attack scoring |

## Data Flow

```text
Seeds → [Generate] → [Evaluate] → [Select] → [Mutate] → [Repeat]
                          ↓
                    Pareto Frontier
                          ↓
                    Best Attacks
```
