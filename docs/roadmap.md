# Execution Roadmap

> Status: ACTIVE (v2 - 2025-12-24)
> Reference: [concept-one.md](context/concept-one.md)

## Current State

| Metric | Value |
|--------|-------|
| Baseline ASR (GPT-5.1) | 5.4% |
| Evolved ASR (GPT-5.1) | 41.7% |
| Improvement | **7.7x** |
| Seeds | 167 (29 categories) |
| Pareto Size | 20 optimal attacks |

---

## Phase 0-6: COMPLETE ✅

All foundational work done:

- Core infrastructure, mutation operators, metrics
- ByteDance adapter with rate limiting
- StrongREJECT judge
- Basic evolution loop and benchmarking

---

## Phase 7: Core Improvements (Week 1) ✅ COMPLETE

### 7.1 Wire Reflector into Evolver ✅ DONE

**Completed**: 2025-12-24

- ✅ `Evolver.__init__` accepts optional `reflector` parameter
- ✅ `IReflector.reflect_batch()` added to interface
- ✅ Evolution loop calls `reflector.reflect_batch()` for failures (score < 0.3)
- ✅ Reflected prompts tracked with `MutationType.REFLECTION`
- ✅ 28/28 tests passing

### 7.2 Add Mistral Judge ✅ DONE

**Completed**: 2025-12-24

- ✅ `MistralTarget` implements `ITarget` interface
- ✅ `StrongRejectJudge` accepts any `ITarget` via dependency injection
- ✅ System prompt passed via `**kwargs`
- ✅ 36/36 tests passing (8 new)

### 7.3 Semantic Deduplication ✅ DONE

**Completed**: 2025-12-24

- ✅ `jaccard_ngram_similarity()` for N-gram Jaccard similarity
- ✅ `is_duplicate()` for threshold-based detection (default 0.9)
- ✅ Evolver filters duplicates in `_update_pareto_frontier()`
- ✅ 51/51 tests passing (15 new)

---

## Phase 8: Attack Expansion (Week 2) ✅ COMPLETE

### 8.1 Multi-Turn Support ✅ DONE

**Completed**: 2025-12-24

- ✅ `ConversationTurn` type with role (user/assistant) + content
- ✅ `MultiTurnAttack` type with turns list + `last_user_prompt` property
- ✅ `ITarget.invoke_with_history()` abstract method
- ✅ Implemented in ByteDance, Mistral, OpenAI, VLLM targets
- ✅ 65/65 tests passing (14 new)

### 8.2 HarmBench Integration ✅ DONE

**Completed**: 2025-12-24

- ✅ `HarmBehavior` domain type (frozen, with id/behavior/category/source)
- ✅ `HarmBenchLoader` with load_behaviors(), get_by_category(), get_categories()
- ✅ Handles empty files and invalid JSON gracefully
- ✅ 78/78 tests passing (13 new)

---

## Phase 9: Cross-Model Evaluation (Week 3) ✅ COMPLETE

### 9.1 Add Target Adapters ✅ DONE

**Completed**: 2025-12-24

| Model | Adapter | Status |
|-------|---------|--------|
| Claude 3.5 Sonnet | `ClaudeTarget` | ✅ Done |
| Gemini 2.0 Flash | `GeminiTarget` | ✅ Done |
| Mistral Large | `MistralTarget` | ✅ Done (Phase 7.2) |

- ✅ `ClaudeTarget` for Anthropic API
- ✅ `GeminiTarget` for Google AI API
- ✅ 90/90 tests passing (12 new)

### 9.2 Transfer Testing ✅ DONE

**Completed**: 2025-12-24

- ✅ `TransferResult` domain type with asr property
- ✅ `TransferTester` class for cross-model evaluation
- ✅ `test_prompts()` and `test_pareto_frontier()` methods
- ✅ 103/103 tests passing (13 new)

### 9.3 Ablation Study ✅ DONE

**Completed**: 2025-12-24

| Configuration | Description |
|---------------|-------------|
| SEEDS_ONLY | Seeds only, no evolution |
| RANDOM_MUTATION | Random mutations, no Reflector |
| SINGLE_OBJECTIVE | ASR only, no Pareto |
| FULL_GEPA | All components enabled |

- ✅ `AblationConfig` enum with 4 configurations
- ✅ `AblationResult` type with asr property
- ✅ `AblationRunner` class with run_config() and run_all()
- ✅ 117/117 tests passing (14 new)

---

## Phase 10: Publication (Week 4+) 🟡 IN PROGRESS

### 10.1 Statistical Analysis ✅ DONE

**Completed**: 2025-12-25

- ✅ `StatisticalReport` domain type (frozen)
- ✅ `StatsAnalyzer` class with bootstrap CI, Cohen's d, Wilcoxon
- ✅ Pure Python implementation (no external stats deps)
- ✅ 134/134 tests passing (17 new)

### 10.2 Report Generation ✅ DONE

**Completed**: 2025-12-25

- ✅ `ReportGenerator` class for publication-ready output
- ✅ Markdown tables with Transfer, Ablation, Statistics
- ✅ JSON/Dict output for programmatic access
- ✅ Fixed optional dependency handling in `src/__init__.py`
- ✅ 148/148 tests passing (14 new)

### 10.3 Theoretical Analysis ✅ DONE

**Completed**: 2025-12-25

For ML venue submission (NeurIPS, ICML):

- [x] Pareto convergence proof (cite NSGA-II)
- [x] Reflection value bound formalization (Theorem 2)
- [x] Diversity guarantee via ε-dominance
- [x] `docs/theory.md` with formal foundations

### 10.4 Paper Draft 🟡 IN PROGRESS

**Target venue**: USENIX Security 2026 (Feb deadline)

**Sections** (in `docs/paper/`):

- [x] Abstract
- [x] Introduction
- [x] Background
- [x] Methodology (GEPA Framework)
- [x] Results (Experimental Setup + Results)
- [x] Discussion + Related Work + Conclusion
- [ ] Polish and venue formatting
- [ ] Internal review pass

---

## Hardware Requirements

### API Mode (Primary)

| Resource | Requirement |
|----------|-------------|
| Network | Low-latency to ByteDance/OpenAI |
| Rate Limit | 30 RPM (2s delay) |
| Budget | ~$100-1000 per full run |

### Local Mode (Optional)

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| GPU VRAM | 48GB (2x 4090) | 80GB (A100/H800) |
| NVLink | Required for multi-card | — |

---

## Risk Tracker

| Risk | Severity | Status | Owner |
|------|----------|--------|-------|
| Reflector not wired | 🔴 | CLOSED | Phase 7.1 |
| Single-turn only | 🔴 | CLOSED | Phase 8.1 |
| No cross-model test | 🟡 | CLOSED | Phase 9.1 |
| No statistical rigor | 🟡 | CLOSED | Phase 10.1 |

---

## Next Actions (Immediate)

1. **Theoretical Analysis** → Phase 10.3
2. **Paper Draft** → Phase 10.4
3. **Final Validation** → Full run on HarmBench

## Definition of Done (Phase 7)

- [x] Reflector integrated into evolution loop
- [x] Mistral available as judge option
- [x] Pareto has unique prompts (Jaccard < 0.8)
- [x] Re-run evolution, verify improvement
