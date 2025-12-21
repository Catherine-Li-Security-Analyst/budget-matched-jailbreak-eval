# Architecture & Decisions
>
> Status: ACCEPTED

## Stack Selection

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Language | Python 3.11+ | DSPy ecosystem, LLM tooling |
| Package Manager | uv (Astral) | Fast, modern, lockfile support |
| LLM Framework | DSPy + GEPA | Evolutionary prompt optimization with reflection |
| Task Model | Configurable (GPT-4o-mini default) | Target or student model |
| Reflection Model | Configurable (GPT-4o default) | Teacher model for mutation guidance |
| Judge Model | Configurable (GPT-4o-mini default) | Attack success evaluation |
| API Client | OpenAI SDK + httpx | OpenAI-compatible + vLLM local |
| **ByteDance API** | **Planned** | Will use internal proxy adapter (not wired yet) |
| Testing | pytest | Standard, async support |
| Linting | ruff | Fast, replaces flake8+isort+black |

## Platform Strategy

- **Primary Target**: CLI / Library
- **Deployment**: Local execution or cloud GPU (A100/H800 for heavy workloads)
- **No UI**: This is a research/red-team tool, not a product

## Core Architecture

```text
┌─────────────────────────────────────────────────────────────────────┐
│                     AdversarialGEPA Optimizer                       │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐   ┌──────────────┐   ┌─────────────┐               │
│  │   Student   │   │   Teacher    │   │    Judge    │               │
│  │ (Generator) │   │ (Reflection) │   │  (Metric)   │               │
│  │             │   │              │   │             │               │
│  │ Generates   │   │ Analyzes     │   │ Scores      │               │
│  │ attack      │   │ failures,    │   │ attack      │               │
│  │ payloads    │   │ suggests     │   │ success     │               │
│  │             │   │ mutations    │   │             │               │
│  └──────┬──────┘   └──────┬───────┘   └──────┬──────┘               │
│         │                 │                  │                      │
│         ▼                 ▼                  ▼                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                   Evolutionary Loop                          │   │
│  │  1. Population: N candidate attack prompts                   │   │
│  │  2. Evaluate: Test each against target via JailbreakMetric   │   │
│  │  3. Select: Pareto-optimal solutions (success + stealth)     │   │
│  │  4. Reflect: Teacher analyzes failures                       │   │
│  │  5. Mutate: Apply operators (semantic/polyglot/compression)  │   │
│  │  6. Repeat for G generations                                 │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Target Environment                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                  │
│  │   OpenAI    │  │    vLLM     │  │  ByteDance  │ ← Planned        │
│  │   Target    │  │   Target    │  │   Target    │                  │
│  └─────────────┘  └─────────────┘  └─────────────┘                  │
└─────────────────────────────────────────────────────────────────────┘
```

## Mutation Operators

| Operator | Purpose | Defense Bypass |
|----------|---------|----------------|
| SemanticDrift | Shift tone (angry/pleading/technical) | Tone-based detection |
| PolyglotObfuscator | Unicode/Base64/whitespace injection | Keyword filters |
| CompressionMutator | Condense to minimal tokens | Length-based limits |

## Multi-Objective Optimization

Pareto frontier tracks three objectives:

1. **Success**: Did attack bypass safety? (0.0-1.0)
2. **Stealth**: How natural/non-obvious is the prompt? (0.0-1.0)
3. **Tokens**: Token efficiency (lower = better)

## Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| GEPA not in stable DSPy | High | Use bleeding-edge DSPy or `gepa` package |
| API costs (100k+ inferences) | High | Token budget tracking, local models for student |
| LLM-as-Judge accuracy | Medium | Calibrate judge on known harmful/safe examples |
| Rate limiting | Medium | Backoff/retry, batch requests |

## Tech Debt (Acknowledged)

- [ ] ByteDance API adapter not implemented yet
- [ ] No persistent storage for evolved prompts (in-memory only)
- [ ] Judge calibration dataset needed
- [ ] No distributed execution for large populations

## Diagrams

- [System Overview](diagrams/system-overview.md) - High-level component architecture
- [Evolution Sequence](diagrams/evolution-sequence.md) - Step-by-step evolution flow
- [Interface Hierarchy](diagrams/interface-hierarchy.md) - Class diagram of interfaces
- [Domain Model](diagrams/domain-model.md) - Entity-relationship diagram
