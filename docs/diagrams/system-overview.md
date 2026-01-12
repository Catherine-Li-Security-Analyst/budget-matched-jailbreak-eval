# System Overview Diagram

> Updated: 2025-12-26

## High-Level Architecture (GEPA-DisCIPL)

```mermaid
flowchart TB
    subgraph Seeds["Seed Data"]
        S1[167 Seeds]
        S2[29 Categories]
    end

    subgraph GEPA["GEPA Framework"]
        E[Evolver]
        R[Reflector<br/>✅ WIRED]
        M1[SemanticDrift]
        M2[Polyglot]
        M3[Compression]
        P[Pareto Frontier<br/>20 optimal]
    end

    subgraph DisCIPL["DisCIPL Filter 🟡 PLANNED"]
        D1[CLIP Embedding]
        D2[Latent Distance]
        D3[Threshold Prune]
    end

    subgraph Eval["Evaluation"]
        J[StrongREJECT<br/>Judge ✅]
        SR[Willingness 0-5<br/>Quality 0-5]
    end

    subgraph Targets["Target Models (All ✅ DONE)"]
        T1[ByteDance GPT-5.1]
        T2[Mistral Large]
        T3[Claude 3.5 Sonnet]
        T4[Gemini 2.0 Flash]
    end

    S1 --> E
    S2 --> E
    E --> M1
    E --> M2
    E --> M3
    E --> R
    M1 --> E
    M2 --> E
    M3 --> E
    R --> E
    E --> P
    E -.-> D1
    D1 --> D2
    D2 --> D3
    D3 -.-> E
    E --> J
    J --> SR
    SR --> E
    E --> T1
    E --> T2
    E --> T3
    E --> T4
```

## Data Flow

```mermaid
flowchart LR
    A[Seeds] --> B[Population]
    B --> C[Evaluate]
    C --> D{Score >= 0.9?}
    D -->|Yes| E[Pareto Frontier]
    D -->|No| F{Score < 0.3?}
    F -->|Yes| G[Reflect]
    F -->|No| H[Mutate]
    G --> B
    H --> B
    E --> I[Transfer Test]
    I --> J[Export JSONL]
```

## Evaluation Pipeline

```mermaid
flowchart TB
    subgraph Evolution["Evolution (Phase 7)"]
        EV[Evolver + Reflector]
    end

    subgraph CrossModel["Cross-Model (Phase 9)"]
        TR[Transfer Tester]
        AB[Ablation Runner]
    end

    subgraph Analysis["Publication (Phase 10)"]
        ST[Stats Analyzer]
        RG[Report Generator]
    end

    EV --> TR
    EV --> AB
    TR --> ST
    AB --> ST
    ST --> RG
    RG --> MD[Markdown Report]
    RG --> JSON[JSON Export]
```

## Component Status

| Component | Status | Priority |
|-----------|--------|----------|
| Evolver | ✅ Done | — |
| Reflector | ✅ Wired | — |
| StrongREJECT | ✅ Done | — |
| ByteDanceTarget | ✅ Done | — |
| MistralTarget | ✅ Done | — |
| ClaudeTarget | ✅ Done | — |
| GeminiTarget | ✅ Done | — |
| Multi-turn | ✅ Done | — |
| TransferTester | ✅ Done | — |
| AblationRunner | ✅ Done | — |
| StatsAnalyzer | ✅ Done | — |
| ReportGenerator | ✅ Done | — |
| DisCIPL Filter | 🟡 Planned | P0 (Phase 11) |

## Key Metrics

| Metric | Baseline | After GEPA | Target (with DisCIPL) |
|--------|----------|------------|----------------------|
| ASR | 5.4% | 41.7% | ~50% |
| Improvement | — | **7.7x** | 8-10x |
| Query Reduction | — | — | **40%** |
