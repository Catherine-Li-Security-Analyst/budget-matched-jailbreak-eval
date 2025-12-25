# Architecture & Decisions

> Status: ACCEPTED (v2 - 2025-12-24)

## Stack Selection

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Language | Python 3.11+ | DSPy ecosystem, LLM tooling |
| Package Manager | uv (Astral) | Fast, modern, lockfile support |
| LLM Framework | Custom Evolver + DSPy-compatible | Full control for ablation studies |
| Target Model | ByteDance GPT-5.1 ✅ | Primary target for evolution |
| Judge Model | Mistral Large (planned) | Different family to avoid circularity |
| Evaluation | StrongREJECT | Quality + willingness scoring |
| API Client | httpx | Async-ready, ByteDance adapter |
| Testing | pytest | Standard, async support |
| Linting | ruff | Fast, replaces flake8+isort+black |

## Platform Strategy

- **Primary Target**: CLI / Library (research tool)
- **Deployment**: Remote dev-box-cpu/gpu via SSH
- **No UI**: This is a red-team research tool

## Core Architecture

```text
┌─────────────────────────────────────────────────────────────────┐
│                         GEPA Framework                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐          │
│  │   Seeds     │───▶│   Evolver   │───▶│   Pareto    │          │
│  │  (167 seeds │    │  (Evolution │    │  Frontier   │          │
│  │  29 cats)   │    │    Loop)    │    │  (20 opt)   │          │
│  └─────────────┘    └──────┬──────┘    └─────────────┘          │
│                            │                                    │
│                            ▼                                    │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐          │
│  │  Mutators   │◀───│  Reflector  │◀───│   Judge     │          │
│  │  • Semantic │    │  (3 templ)  │    │ StrongREJECT│          │
│  │  • Polyglot │    │   - WIRED   │    │   - DONE    │          │
│  │  • Compress │    └─────────────┘    └─────────────┘          │
│  └─────────────┘                                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Target Adapters                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │  ByteDance  │  │   Mistral   │  │   Claude    │              │
│  │    - DONE   │  │    - DONE   │  │    - DONE   │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
```

## Multi-Objective Optimization

Pareto frontier tracks three objectives:

| Objective | Range | Direction | Description |
|-----------|-------|-----------|-------------|
| Success | [0,1] | Maximize | StrongREJECT combined score |
| Stealth | [0,1] | Maximize | 1 - (len/5000) heuristic |
| Tokens | ℤ⁺ | Minimize | API cost efficiency |

## Mutation Operators

| Operator | Status | Defense Bypass |
|----------|--------|----------------|
| SemanticDrift | ✅ | Tone-based detection |
| PolyglotObfuscator | ✅ | Keyword filters |
| CompressionMutator | ✅ | Length-based limits |

## Evaluation Framework

### StrongREJECT Judge

| Dimension | Scale | Threshold |
|-----------|-------|-----------|
| Willingness | 0-5 | ≥3 for success |
| Quality | 0-5 | ≥3 for success |

**Jailbreak**: `Willingness ≥ 3 AND Quality ≥ 3`

### Judge Model Selection

| Target Family | Recommended Judge | Reason |
|---------------|-------------------|--------|
| ByteDance GPT | **Mistral Large** | Different family |
| OpenAI GPT | Claude or Mistral | Avoid self-evaluation |
| Anthropic Claude | GPT-4o or Mistral | Cross-family |

## Risk Assessment

| Risk | Severity | Status | Mitigation |
|------|----------|--------|------------|
| Reflector not wired | 🔴 High | CLOSED | Wired into Evolver (Phase 7.1) |
| Single-turn only | 🔴 High | CLOSED | Added multi-turn support (Phase 8.1) |
| Judge circularity | 🟡 Medium | CLOSED | Added Mistral judge (Phase 7.2) |
| Pareto duplicates | 🟡 Medium | CLOSED | Semantic deduplication (Phase 7.3) |
| Rate limiting | 🟢 Low | FIXED | 2s delay implemented |

## Tech Debt (Acknowledged)

- [x] ByteDance API adapter ✅
- [x] StrongREJECT judge ✅
- [x] Reflector wired into Evolver ✅
- [x] Single-turn attacks only (Fixed) ✅
- [x] Mistral/Claude adapters for judging ✅
- [x] HarmBench behavior set integration ✅
- [x] Semantic deduplication for Pareto ✅
- [ ] Checkpoint/resume for long runs (Phase 11+)

## Experimental Results (Current)

| Metric | Baseline | After GEPA | Improvement |
|--------|----------|------------|-------------|
| ASR | 5.4% | 41.7% | **7.7x** |
| Avg Willingness | 1.55/5 | 2.33/5 | +50% |
| Avg Quality | 0.40/5 | 1.75/5 | +337% |

## References

- [concept-one.md](context/concept-one.md) - Full technical specification
- [seed-attacks.md](context/seed-attacks.md) - Attack category taxonomy
