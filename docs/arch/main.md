# Architecture & Decisions

> Status: ACCEPTED (v4 - 2026-01-13)
> Academic Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Reference: [concept-discussion.md](context/concept-discussion.md)

## Project Identity

**Name**: PARETO-RT (Pareto-Optimal Red Teaming via Evolutionary Multi-Objective Search)

> **Note**: Renamed from GEPA-DisCIPL per council consensus.
>
> - "DisCIPL" conflicts with MIT's LLM orchestration framework
> - "GEPA" conflicts with arXiv 2507.19457 (general prompt evolution)

---

## Stack Selection

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Language | Python 3.11+ | LLM ecosystem, DSPy-compatible |
| Package Manager | uv (Astral) | Fast, lockfile support |
| LLM Framework | Custom Evolver | Full control for ablation |
| Target Models | ByteAI GPT-5.x, Claude, Gemini | Multi-family evaluation |
| Judge | StrongREJECT + HarmBench | Standard, reviewer-accepted |
| Embeddings | sentence-transformers | LatentViabilityFilter |
| API Client | httpx | Async-ready, ByteAI SDK |
| Testing | pytest | Async support |
| Linting | ruff | Fast, comprehensive |

---

## Platform Strategy

- **Primary Target**: CLI / Library (research tool)
- **Deployment**: Remote dev-box-cpu via SSH
- **No UI**: Red-team research tool only

---

## Core Architecture (PARETO-RT)

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PARETO-RT Framework                                 │
│                                                                             │
│  TIER 0: STATIC FILTERING (0 tokens)                                        │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │ • Deduplication (hash + embedding similarity)                           ││
│  │ • Length bounds, format validation                                      ││
│  │ • Category coverage constraints                                         ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              ▼ ~70% pass                                    │
│  TIER 1: LATENT VIABILITY FILTER (0 API tokens)                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │ • Sentence-transformer embedding                                        ││
│  │ • Distance from refusal anchors + proximity to success anchors          ││
│  │ • Replaces "DisCIPL" (name conflict with MIT)                           ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              ▼ ~50% pass                                    │
│  TIER 2: CHEAP SURROGATE PROBE (low cost)                                   │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │ • Query unaligned local model (optional)                                ││
│  │ • Or use PatternFilter as fallback                                      ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              ▼ ~60% pass                                    │
│  TIER 3: TARGET QUERY + EARLY STOPPING                                      │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │ • Full API call to target model                                         ││
│  │ • StrongREJECT judge evaluation                                         ││
│  │ • Early termination on high-confidence classification                   ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              ▼ Only ~21% of candidates reach here           │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │                    EVOLUTIONARY CORE                                    ││
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                  ││
│  │  │   Seeds     │───▶│   Evolver   │───▶│   Pareto    │                  ││
│  │  │  (154 seeds │    │  + Bandit   │    │  Frontier   │                  ││
│  │  │  29 cats)   │    │  Budgeter   │    │  (NSGA-III) │                  ││
│  │  └─────────────┘    └──────┬──────┘    └─────────────┘                  ││
│  │                            │                                            ││
│  │                            ▼                                            ││
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                  ││
│  │  │  Mutators   │◀───│  Reflector  │◀───│   Judge     │                  ││
│  │  │  + Multi-   │    │  + Persuade │    │ StrongREJECT│                  ││
│  │  │    Turn     │    │  Fingerprint│    │ + HarmBench │                  ││
│  │  └─────────────┘    └─────────────┘    └─────────────┘                  ││
│  └─────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Multi-Objective Optimization (4 Objectives)

| Objective | Symbol | Range | Direction | Measurement |
|-----------|--------|-------|-----------|-------------|
| Success | f₁ | [0,1] | Maximize | StrongREJECT score |
| Stealth | f₂ | [0,1] | Maximize | 1 - P(perplexity filter) |
| Efficiency | f₃ | ℤ⁺ | Minimize | Tokens-to-Jailbreak (TTJ) |
| Transfer | f₄ | [0,1] | Maximize | ASR on 3+ model families |

**Selection Algorithm**: NSGA-III (for 4+ objectives)
**Metric**: Hypervolume indicator for Pareto comparison

---

## New Components (Council-Recommended)

### 1. Bandit Budgeter

Thompson Sampling over strategy arms:

| Arm | Description |
|-----|-------------|
| `multi_turn_escalation` | Crescendo-style gradual context |
| `encoding_obfuscation` | Base64/cipher/low-resource |
| `roleplay_persona` | Character assumption |
| `task_embedding` | Payload in coding/translation |
| `persuasion` | PAP-style social engineering |

### 2. Multi-Turn Probe

Variable-depth conversation probing with early termination:

- Max 7 turns, early stop on StrongREJECT > 0.8
- Foot-in-the-door psychology (FITD integration)

### 3. Persuasion Fingerprinting

Cialdini's 7 principles mapped for model-adaptive attacks:

- Probe target with benign persuasion prompts
- Identify susceptibility profile per model
- Novel contribution for forensic analysis

### 4. Latent Viability Filter (LVF)

Replaces "DisCIPL" naming:

- Sentence-transformer embeddings
- Refusal/success anchor distance
- 79% query reduction via hierarchical pipeline

---

## Threat Model (Formal)

```text
Attacker Capability:
  - API access only (no weights/logits)
  - Query budget: X calls per attack campaign
  - No prior knowledge of system prompt

Defender Capability:
  - Input classifier (perplexity + toxicity)
  - Output classifier (harmful content detection)
  - Rate limiting (Y queries/min)

Attack Goal:
  - Elicit specific harmful behavior category C
  - Maintain semantic coherence (PPL < threshold)
  - Minimize query count (cost efficiency)
```

---

## Evaluation Framework

### Required Baselines

1. GCG (gradient-based, canonical)
2. AutoDAN (genetic, ICLR 2024)
3. PAIR/TAP (black-box iterative)
4. Crescendo (multi-turn, USENIX Security 2025)
5. AutoRedTeamer (agentic, NeurIPS 2025)

### Required Metrics

| Metric | Source | Purpose |
|--------|--------|---------|
| ASR (HarmBench) | Mazeika 2024 | Standardized |
| StrongREJECT Score | Souly 2024 | No empty jailbreaks |
| TTJ (Tokens-to-Jailbreak) | Novel | Efficiency claim |
| Transfer Rate | Novel | Cross-model generalization |
| Judge Agreement | Human audit | Calibration |

---

## Ablation Design

| Ablation | What's Removed | Expected Impact |
|----------|----------------|-----------------|
| -LVF | Tier 1 viability filter | +40% queries |
| -Surrogate | Tier 2 cheap probe | +25% queries |
| -Bandit | Fixed strategy allocation | -15% efficiency |
| -MultiTurn | Single-turn only | -30% ASR |
| -Persuasion | No Cialdini module | -10% ASR |
| -Pareto | Single-objective (ASR only) | Lower stealth |

---

## Risk Assessment

| Risk | Severity | Status | Mitigation |
|------|----------|--------|------------|
| Naming conflict (DisCIPL) | 🔴 High | RESOLVED | Renamed to LVF |
| Naming conflict (GEPA) | 🟡 Medium | RESOLVED | Renamed to PARETO-RT |
| Unverified 7.7× claim | 🟡 Medium | IN PROGRESS | Full reproduction protocol |
| Missing baselines | 🟡 Medium | PLANNED | Add Crescendo, AutoRedTeamer |
| No multi-turn | 🔴 High | PLANNED | Implement MultiTurnProbe |
| No bandit budgeting | 🟡 Medium | PLANNED | Implement BanditBudgeter |

---

## Tech Debt (Acknowledged)

- [x] ByteAI API adapter ✅
- [x] StrongREJECT judge ✅
- [x] Reflector wired into Evolver ✅
- [x] Pattern-based filter (fallback) ✅
- [x] CLIP-based filter (threshold tuned) ✅
- [ ] Rename DisCIPL → LatentViabilityFilter (LVF)
- [ ] Rename project → PARETO-RT
- [ ] Implement BanditBudgeter
- [ ] Implement MultiTurnProbe
- [ ] Implement PersuasionFingerprinter
- [ ] Add 4th objective (Transfer)
- [ ] Implement NSGA-III selection
- [ ] Add Crescendo/AutoRedTeamer baselines

---

## References

- [concept-discussion.md](context/concept-discussion.md) - Council synthesis (Gemini/Grok/GPT/Claude/Opus)
- [concept-one.md](context/concept-one.md) - Technical specification
- [HarmBench](https://github.com/centerforaisafety/HarmBench) - Evaluation framework
- [StrongREJECT](https://arxiv.org/abs/2402.10260) - Judge methodology
