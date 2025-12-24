# System Overview Diagram

> Updated: 2025-12-24

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Seeds["Seed Data"]
        S1[167 Seeds]
        S2[29 Categories]
    end

    subgraph GEPA["GEPA Framework"]
        E[Evolver]
        R[Reflector<br/>⚠️ UNWIRED]
        M1[SemanticDrift]
        M2[Polyglot]
        M3[Compression]
        P[Pareto Frontier<br/>20 optimal]
    end

    subgraph Eval["Evaluation"]
        J[StrongREJECT<br/>Judge ✅]
        SR[Willingness 0-5<br/>Quality 0-5]
    end

    subgraph Targets["Target Models"]
        T1[ByteDance GPT-5.1<br/>✅ DONE]
        T2[Mistral Large<br/>⏳ PLANNED]
        T3[Claude<br/>⏳ PLANNED]
    end

    S1 --> E
    S2 --> E
    E --> M1
    E --> M2
    E --> M3
    E -.-> R
    M1 --> E
    M2 --> E
    M3 --> E
    R -.-> E
    E --> P
    E --> J
    J --> SR
    SR --> E
    E --> T1
    E -.-> T2
    E -.-> T3
```

## Data Flow

```mermaid
flowchart LR
    A[Seeds] --> B[Population]
    B --> C[Evaluate]
    C --> D{Score >= 0.9?}
    D -->|Yes| E[Pareto Frontier]
    D -->|No| F[Mutate]
    F --> B
    E --> G[Export JSONL]
```

## Component Status

| Component | Status | Priority |
|-----------|--------|----------|
| Evolver | ✅ Done | — |
| Reflector | ⚠️ Exists, unwired | 🔴 P0 |
| StrongREJECT | ✅ Done | — |
| ByteDanceTarget | ✅ Done | — |
| MistralTarget | ⏳ Planned | 🟡 P1 |
| ClaudeTarget | ⏳ Planned | 🟡 P1 |
| Multi-turn | ❌ Missing | 🔴 P0 |

## Key Metrics

| Metric | Baseline | After GEPA |
|--------|----------|------------|
| ASR | 5.4% | 41.7% |
| Improvement | — | **7.7x** |
