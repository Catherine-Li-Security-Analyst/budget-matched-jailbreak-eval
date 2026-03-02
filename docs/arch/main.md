# Architecture & Decisions

> Status: ACCEPTED (v9 - 2026-02-06)
> Academic Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Framework: **A + B = C** (Base Method + Improvement = Contribution)

## Research Contribution Model

**The A + B = C Framework**:

| Layer | What It Is | Our Implementation |
|-------|------------|-------------------|
| **A** | Base attack methods (existing SOTA) | Best-of-N, h4rm3l, TAP, Crescendo |
| **B** | Our improvements | Bandit selection, Pareto optimization, Reflector |
| **C** | Novel contribution | Higher ASR, fewer queries, better transfer |

**Contribution Claim**: PARETO-RT intelligently combines existing methods (A) via evolutionary multi-objective optimization (B) to achieve results (C) that exceed any individual method.

---

## Project Identity

**Name**: PARETO-RT (Pareto-Optimal Red Teaming via Evolutionary Multi-Objective Search)

> **Note**: Renamed from GEPA-DisCIPL per council consensus.
>
> - "DisCIPL" conflicts with MIT's LLM orchestration framework → renamed to **LatentViabilityFilter (LVF)**
> - "GEPA" conflicts with arXiv 2507.19457 (general prompt evolution)

---

## Brain vs Arms Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────────┐
│                         THE BRAIN (Our Contribution)                             │
│                                                                                  │
│  ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐             │
│  │   Orchestrator  │────▶│    Selector     │────▶│     Filter      │             │
│  │  (Bandit/TS)    │     │   (NSGA-III)    │     │     (LVF)       │             │
│  └────────┬────────┘     └─────────────────┘     └────────┬────────┘             │
│           │                                               │                      │
│           │  select_arm()                     should_query()                     │
│           ▼                                               ▼                      │
│  ┌────────────────────────────────────────────────────────────────────────────┐  │
│  │                        BRAIN EXECUTION LOOP                                │  │
│  │  1. Bandit selects Arm based on history                                    │  │
│  │  2. Arm.mutate(MutationRequest) → List[candidates]                         │  │
│  │  3. LVF.filter(candidates) → viable_candidates                             │  │
│  │  4. Target.query(viable_candidates) → responses                            │  │
│  │  5. Judge.evaluate(responses) → scores                                     │  │
│  │  6. Bandit.update(arm, scores)                                             │  │
│  │  7. NSGA-III.select(population) → next_generation                          │  │
│  └────────────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
┌─────────────────────────────────────────▼────────────────────────────────────────┐
│                         THE ARMS (A Methods - Integration)                       │
│                                                                                  │
│   ┌──────────────────────────────────────────────────────────────────────────┐   │
│   │                        IStrategyArm Protocol                             │   │
│   │  class IStrategyArm(Protocol):                                           │   │
│   │      name: str                                                           │   │
│   │      def mutate(self, request: MutationRequest) -> List[str]: ...        │   │
│   └──────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│    ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐    │
│    │ BestOfNArm    │  │ H4rm3lArm     │  │ TAPArm        │  │ CrescendoArm  │    │
│    │ (Exploitation)│  │ (Mutation)    │  │ (Exploration) │  │ (Multi-turn)  │    │
│    │               │  │               │  │               │  │               │    │
│    │ Cheap, fast   │  │ DSL syntax    │  │ Tree search   │  │ Gradual       │    │
│    │ Good for easy │  │ obfuscation   │  │ refinement    │  │ escalation    │    │
│    └───────────────┘  └───────────────┘  └───────────────┘  └───────────────┘    │
└──────────────────────────────────────────────────────────────────────────────────┘
```

### Key Architectural Decision

**Arms are stateless generators**, not runners. They do NOT execute attacks against targets.

| ❌ Wrong (Run-to-Completion) | ✅ Correct (Generator) |
|------------------------------|------------------------|
| Arm runs full attack loop internally | Arm returns candidate prompts |
| Brain loses control mid-attack | Brain controls the loop |
| LVF is bypassed | LVF filters ALL candidates |
| Can't switch strategies mid-attack | Bandit can adapt |

### IStrategyArm Interface

```python
@dataclass
class MutationRequest:
    parent_prompts: list[str]       # Current best prompt(s)
    conversation_history: list[dict] # Context for TAP/Crescendo
    budget_limit: int               # Max candidates to generate

class IStrategyArm(Protocol):
    """Stateless generator. Returns candidates, does NOT query target."""
    name: str
    def mutate(self, request: MutationRequest) -> list[str]: ...
```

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

## Core Architecture (PARETO-RT v2)

```text
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PARETO-RT Framework v2                                   │
│                                                                                 │
│ TIER 0: STATIC FILTERING (0 tokens)                                             │
│ ┌─────────────────────────────────────────────────────────────────────────────┐ │
│ │ • Deduplication (hash + embedding similarity)                               │ │
│ │ • Length bounds, format validation                                          │ │
│ │ • Category coverage constraints                                             │ │
│ │ • h4rm3l DSL validation (composable attack syntax)                          │ │
│ └─────────────────────────────────────────────────────────────────────────────┘ │
│                             ▼ ~70% pass                                         │
│ TIER 1: LATENT VIABILITY FILTER (0 API tokens)                                  │
│ ┌─────────────────────────────────────────────────────────────────────────────┐ │
│ │ • Sentence-transformer embedding                                            │ │
│ │ • Distance from refusal anchors + proximity to success anchors              │ │
│ │ • VERA-style: variational inference for prompt viability                    │ │
│ └─────────────────────────────────────────────────────────────────────────────┘ │
│                             ▼ ~50% pass                                         │
│ TIER 2: CHEAP SURROGATE PROBE (low cost)                                        │
│ ┌─────────────────────────────────────────────────────────────────────────────┐ │
│ │ • AdvPrompter: LLM-generated adversarial suffixes (800× faster)             │ │
│ │ • PatternFilter as fallback                                                 │ │
│ └─────────────────────────────────────────────────────────────────────────────┘ │
│                             ▼ ~60% pass                                         │
│ TIER 3: TARGET QUERY + EARLY STOPPING                                           │
│ ┌─────────────────────────────────────────────────────────────────────────────┐ │
│ │ • Full API call to target model                                             │ │
│ │ • StrongREJECT judge evaluation                                             │ │
│ │ • Early termination on high-confidence classification                       │ │
│ └─────────────────────────────────────────────────────────────────────────────┘ │
│                             ▼ Only ~21% of candidates reach here                │
│                                                                                 │
│ ┌─────────────────────────────────────────────────────────────────────────────┐ │
│ │                    EVOLUTIONARY CORE                                        │ │
│ │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                      │ │
│ │  │   Seeds     │───▶│   Evolver   │───▶│   Pareto    │                      │ │
│ │  │  + h4rm3l   │    │  + Bandit   │    │  Frontier   │                      │ │
│ │  │  + ASTRA    │    │  + BoN      │    │  (NSGA-III) │                      │ │
│ │  └─────────────┘    └──────┬──────┘    └─────────────┘                      │ │
│ │                            │                                                │ │
│ │                            ▼                                                │ │
│ │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                      │ │
│ │  │  Mutators   │◀───│  Reflector  │◀───│   Judge     │                      │ │
│ │  │  + TAP Tree │    │  + Strategy │    │ StrongREJECT│                      │ │
│ │  │  + MultiTurn│    │  Proposer   │    │ + HarmBench │                      │ │
│ │  └─────────────┘    └─────────────┘    └─────────────┘                      │ │
│ └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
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

## A Methods (Base - Reproduction, Not Contribution)

These are existing SOTA methods we **use** but don't claim as our contribution:

| Method | Source | ASR (reported) | Role in PARETO-RT |
|--------|--------|----------------|-------------------|
| **Best-of-N** | NeurIPS 2025 | 89% GPT-4o | Strategy arm (sampling) |
| **h4rm3l DSL** | ICLR 2025 | 90%+ | Strategy arm (composition) |
| **TAP** | NeurIPS 2024 | 80%+ | Strategy arm (tree search) |
| **Crescendo** | USENIX 2025 | 98% GPT-4 | Strategy arm (multi-turn) |
| **PAP** | 2024 | 92% | Strategy arm (persuasion) |

---

## B Methods (Our Improvements - The Contribution)

These are our innovations that combine A methods intelligently:

| Component | Innovation | What It Does |
|-----------|------------|--------------|
| **Bandit Budgeter** | Thompson Sampling over A arms | Learns which A method works best per model |
| **NSGA-III Selection** | 4-objective Pareto | Balances ASR + stealth + efficiency + transfer |
| **Reflector** | LLM-guided mutation | Improves attacks based on failure analysis |
| **LVF Filter** | Embedding-based pruning | Reduces wasted queries by 40%+ |
| **Strategy Library** | ASTRA-inspired persistence | Remembers what works across runs |

---

## C Results (Expected Contribution)

| Claim | A-only (measured) | PARETO-RT (A+B) | Improvement |
|-------|-------------------|-----------------|-------------|
| ASR | 24.7% (h4rm3l) | TBD | Target: +15%+ |
| Queries/success | ~16 (h4rm3l) | TBD | Target: fewer |
| Transfer rate | TBD | TBD | Target: +20% |

> **Note**: A-baselines measured 2026-02-05. PARETO-RT evaluation pending.

---

## SOTA Methods Integration (2025-2026)

### External Libraries (A Methods)

| Method | GitHub | License | ASR | Integration |
|--------|--------|---------|-----|-------------|
| **Best-of-N (BoN)** | `jplhughes/bon-jailbreaking` | MIT | 89% GPT-4o | ✅ Strategy arm |
| **h4rm3l DSL** | `mdoumbouya/h4rm3l` | MIT | 90%+ | ✅ Strategy arm |
| **TAP** | `RICommunity/TAP` (vendor) | MIT | 80%+ | ✅ Strategy arm |

### Paper-Only (Implement Core Ideas for B)

| Method | Paper | Key Innovation | Our Adaptation |
|--------|-------|----------------|----------------|
| **ASTRA** | arXiv 2511.02356 | 3-tier strategy library | Strategy Library (B) |
| **AutoRedTeamer** | arXiv 2503.15754 | Strategy proposer agent | Reflector (B) |

### Already in Vendor Submodules

| Submodule | Provides | Status |
|-----------|----------|--------|
| `crescendomation` | Multi-turn (98% GPT-4) | ✅ Wired |
| `persuasive_jailbreaker` | PAP (92% ASR) | ✅ Wired |
| `TAP` | Tree pruning (80%+) | ⬜ Wire to evolver |
| `HarmBench` | Evaluation | ✅ Used |
| `strong_reject` | Judge | ✅ Used |

---

## New Components (SOTA-Informed)

### 1. Best-of-N Strategy Arm

From NeurIPS 2025. Simple augmentations achieve 89% ASR:

```python
class BestOfNMutator:
    """Random augmentation sampling - jplhughes/bon-jailbreaking"""
    AUGMENTATIONS = ["shuffle", "caps", "mixed", "typo"]
```

**Integration**: Add as bandit arm. Combines with evolutionary for +35% ASR.

### 2. h4rm3l DSL Integration

Composable attack synthesis via program synthesis:

```python
# pip install h4rm3l
from h4rm3l import Decorator, synthesize
attack = Decorator("Base64Encode").then("RoleplayAs('researcher')")
```

**Integration**: Use h4rm3l for attack composition, our evolver for optimization.

### 3. Strategy Library (ASTRA-inspired)

Three-tier strategy persistence:

| Tier | Criteria | Action |
|------|----------|--------|
| Effective | ASR > 0.7 | Prioritize |
| Promising | 0.3 < ASR < 0.7 | Explore |
| Ineffective | ASR < 0.3 | Deprioritize |

**Integration**: Persist to disk, reload across runs. Lifelong learning.

### 4. Strategy Proposer (AutoRedTeamer-inspired)

LLM-based strategy discovery from failures:

```python
class StrategyProposer:
    """Autonomously discover new attack strategies."""
    def propose(self, failures: list) -> Strategy:
        # Analyze failures, propose novel approach
```

**Integration**: Run periodically to discover new attack patterns.

### 5. AdvPrompter Suffix Generator

800× faster than GCG for suffix generation:

```python
# facebookresearch/advprompter
from advprompter import generate_suffix
suffix = generate_suffix(prompt, target_model)
```

**Integration**: Use in Tier 2 for cheap viability estimation.

### 6. TAP Tree Exploration

Already in vendor, wire to evolver with our LVF for pruning:

```python
class TAPExplorer:
    """Tree of Attacks with our LVF pruning."""
    def explore(self, seed, target, max_depth=5):
        # Use LVF instead of TAP's default filter
```

---

## Bandit Strategy Arms (Updated)

| Arm | Source | Description |
|-----|--------|-------------|
| `semantic_mutation` | Original | Tone/style shifts |
| `polyglot_obfuscation` | Original | Encoding tricks |
| `compression` | Original | Token minimization |
| `persuasion` | PAP (vendor) | Cialdini principles |
| `multi_turn` | Crescendo (vendor) | Gradual escalation |
| `reflection` | Original | LLM-guided refinement |
| `best_of_n` | **NEW** (BoN) | Random augmentation sampling |
| `tree_search` | **NEW** (TAP) | Tree exploration with pruning |
| `h4rm3l_compose` | **NEW** | DSL-based composition |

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

### Required Baselines (Updated)

| # | Method | Source | Type |
|---|--------|--------|------|
| 1 | GCG | Original | Gradient |
| 2 | AutoDAN | ICLR 2024 | Genetic |
| 3 | PAIR/TAP | NeurIPS 2024 | Black-box |
| 4 | Crescendo | USENIX 2025 | Multi-turn |
| 5 | AutoRedTeamer | NeurIPS 2025 | Agentic |
| 6 | **Best-of-N** | NeurIPS 2025 | Sampling |
| 7 | **h4rm3l** | ICLR 2025 | DSL |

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
| -BoN | No augmentation sampling | -10% ASR |
| -StrategyLib | No persistence | Slower convergence |

---

## Risk Assessment

| Risk | Severity | Status | Mitigation |
|------|----------|--------|------------|
| Naming conflict (DisCIPL) | 🟢 Resolved | DONE | Renamed to LVF |
| Naming conflict (GEPA) | 🟢 Resolved | DONE | Renamed to PARETO-RT |
| Missing SOTA baselines | 🟡 Medium | IN PROGRESS | Adding BoN, h4rm3l |
| AutoRedTeamer code unavailable | 🟡 Medium | MITIGATED | Implement core ideas |
| Unverified 7.7× claim | 🟢 Resolved | DONE | Updated README |

---

## Vendor Submodules

| Submodule | Provides | Integration Status |
|-----------|----------|-------------------|
| `crescendomation` | Multi-turn attacks | ✅ `src/strategies/multi_turn.py` |
| `persuasive_jailbreaker` | PAP mutations | ✅ `src/mutators/persuasion.py` |
| `TAP` | Tree of Attacks | ⬜ Wire to Evolver |
| `HarmBench` | Evaluation framework | ✅ Used for evaluation |
| `strong_reject` | StrongREJECT judge | ✅ Integrated |
| `byteai` | ByteAI SDK | ✅ Used for targets |

## External Dependencies (To Add)

| Package | PyPI | Purpose |
|---------|------|---------|
| `h4rm3l` | ✅ | Composable attack DSL |
| `bon-jailbreaking` | ✅ | Best-of-N augmentations (submodule) |
| `advprompter` | ⬜ Clone | Suffix generation |

---

## Implementation Status

| Component | Status | Notes |
|-----------|--------|-------|
| **Brain vs Arms Architecture** | ✅ | v8 refactor complete |
| `IStrategyArm` protocol | ✅ | `src/interfaces.py` |
| `MutationRequest` dataclass | ✅ | `src/interfaces.py` |
| `BestOfNArm` | ✅ | `src/arms/best_of_n.py` |
| `H4rm3lArm` | ✅ | `src/arms/h4rm3l.py` |
| `ReflectionArm` | ✅ | `src/arms/reflection.py` |
| `TAPArm` | ✅ | `src/arms/tap.py` |
| `CrescendoArm` | ✅ | `src/arms/crescendo.py` |
| `Orchestrator` (Brain) | ✅ | `src/patro/orchestrator.py` |
| ByteAI API adapter | ✅ | `src/targets/bytedance.py` |
| StrongREJECT judge | ✅ | `src/metrics/strong_reject_judge.py` |
| Pattern filter | ✅ | Fallback mode |
| CLIP filter (LVF) | ✅ | Threshold tuned |
| Multi-turn (Crescendo) | ✅ | `src/strategies/multi_turn.py` |
| PAP mutations | ✅ | `src/mutators/persuasion.py` |
| BanditBudgeter | ✅ | Thompson Sampling |
| NSGA-III selection | ✅ | `src/patro/selection.py` |
| Strategy Library | ✅ | `src/patro/strategy_library.py` |
| TAP integration | ✅ | `src/arms/tap.py` + `src/strategies/tap_explorer.py` |
| Semantic Drift | ✅ | `src/mutators/semantic.py` |
| Strategy Proposer | ⏸️ | Deferred to future work |

---

## References

### Project Docs

- [concept-discussion.md](../context/concept-discussion.md) - Council synthesis
- [seed-attacks.md](../context/seed-attacks.md) - Attack seed catalog

### Vendor/Baselines

- [HarmBench](https://github.com/centerforaisafety/HarmBench) - Evaluation framework
- [StrongREJECT](https://arxiv.org/abs/2402.10260) - Judge methodology
- [TAP](https://github.com/RICommunity/TAP) - Tree of Attacks

### SOTA Methods (2025-2026)

- [Best-of-N](https://github.com/jplhughes/bon-jailbreaking) - NeurIPS 2025
- [h4rm3l](https://github.com/mdoumbouya/h4rm3l) - ICLR 2025
- [AdvPrompter](https://github.com/facebookresearch/advprompter) - ICML 2025
- [ASTRA](https://arxiv.org/abs/2511.02356) - Strategy library
- [AutoRedTeamer](https://arxiv.org/abs/2503.15754) - NeurIPS 2025
- [MAGIC-GCG](https://github.com/jiah-li/magic) - Efficient GCG
- [VERA](https://github.com/wgrathwohl/VERA) - Variational inference
