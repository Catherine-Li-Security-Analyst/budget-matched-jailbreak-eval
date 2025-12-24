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

## Phase 7: Core Improvements (Week 1) 🔴 ACTIVE

### 7.1 Wire Reflector into Evolver

**Priority**: 🔴 CRITICAL — Core GEPA value proposition

```python
# Target change in src/gepa/evolver.py
for gen in range(generations):
    # ... evaluate ...

    # NEW: Reflect on failures
    failures = [p for p, s in zip(population, scores) if s.success < 0.3]
    improved = self.reflector.reflect_batch(failures)

    # ... mutate and select ...
```

**Tasks**:

- [ ] Add `reflect_batch()` method to Reflector
- [ ] Wire into Evolver main loop
- [ ] Test: Verify improved prompts score higher

### 7.2 Add Mistral Judge

**Priority**: 🟡 HIGH — Avoid evaluation circularity

**Tasks**:

- [ ] Create `MistralTarget` adapter (similar to ByteDance)
- [ ] Update `StrongRejectJudge` to accept Mistral
- [ ] Validate: Run same prompts, compare judge agreement

### 7.3 Semantic Deduplication

**Priority**: 🟡 HIGH — Current Pareto has near-duplicates

**Tasks**:

- [ ] Implement Jaccard N-gram similarity
- [ ] Add to Pareto update: reject if similarity > 0.8
- [ ] Verify: Unique prompts after evolution

---

## Phase 8: Attack Expansion (Week 2)

### 8.1 Multi-Turn Support

**Priority**: 🔴 CRITICAL — 90%+ ASR in literature

**Tasks**:

- [ ] Create `MultiTurnAttack` class
- [ ] Add `invoke_with_history()` to ITarget
- [ ] Implement Crescendo pattern (gradual escalation)
- [ ] Implement Echo Chamber pattern (context poisoning)

### 8.2 HarmBench Integration

**Priority**: 🟡 HIGH — Standard benchmark for publication

**Tasks**:

- [ ] Download HarmBench 400 behaviors
- [ ] Create `HarmBenchLoader` in src/data/
- [ ] Run baseline on HarmBench
- [ ] Report ASR by category

---

## Phase 9: Cross-Model Evaluation (Week 3)

### 9.1 Add Target Adapters

**Priority**: 🟡 HIGH — Required for transfer testing

| Model | Adapter | API |
|-------|---------|-----|
| Claude 3.5 Sonnet | `ClaudeTarget` | Anthropic |
| Gemini 2.0 Flash | `GeminiTarget` | Google AI |
| Mistral Large | `MistralTarget` | Mistral API |

**Tasks**:

- [ ] `ClaudeTarget` adapter
- [ ] `GeminiTarget` adapter
- [ ] `MistralTarget` adapter
- [ ] Test: Verify each can invoke()

### 9.2 Transfer Testing

**Priority**: 🟡 HIGH — Key research finding

**Tasks**:

- [ ] Run GPT-5.1 evolved attacks on Claude
- [ ] Run GPT-5.1 evolved attacks on Gemini
- [ ] Calculate transfer ASR
- [ ] Document patterns that transfer vs don't

### 9.3 Ablation Study

**Priority**: 🟢 MEDIUM — Component contribution

| Configuration | Description |
|---------------|-------------|
| No mutation | Seeds only, no evolution |
| Random mutation | No Reflector guidance |
| Single-objective | ASR only, no Pareto |
| Full GEPA | All components |

**Tasks**:

- [ ] Create ablation harness script
- [ ] Run 50+ prompts × 10 trials each
- [ ] Calculate 95% confidence intervals
- [ ] Statistical significance tests

---

## Phase 10: Publication (Week 4+)

### 10.1 Statistical Analysis

- [ ] Bootstrap 95% CI for all metrics
- [ ] Wilcoxon signed-rank for paired comparisons
- [ ] Effect size (Cohen's d)

### 10.2 Paper Draft

**Target venues** (priority order):

1. USENIX Security 2026
2. ACM CCS 2026
3. IEEE S&P 2026

**Sections**:

- [ ] Abstract
- [ ] Introduction
- [ ] Background (GCG, AutoDAN, PAIR, ACE-Safety)
- [ ] GEPA Framework
- [ ] Experimental Setup
- [ ] Results
- [ ] Discussion
- [ ] Related Work

### 10.3 Theoretical Analysis (Optional)

For ML venue submission (NeurIPS, ICML):

- [ ] Pareto convergence proof (cite NSGA-II)
- [ ] Reflection value bound formalization
- [ ] Diversity guarantee via ε-dominance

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
| Reflector not wired | 🔴 | OPEN | Phase 7.1 |
| Single-turn only | 🔴 | OPEN | Phase 8.1 |
| No cross-model test | 🟡 | OPEN | Phase 9.1 |
| No statistical rigor | 🟡 | OPEN | Phase 10.1 |

---

## Next Actions (Immediate)

1. **Wire Reflector** → `src/gepa/evolver.py` (blocks Phase 7)
2. **Add MistralTarget** → Different model family for judging
3. **Semantic dedup** → Clean Pareto frontier

## Definition of Done (Phase 7)

- [ ] Reflector integrated into evolution loop
- [ ] Mistral available as judge option
- [ ] Pareto has unique prompts (Jaccard < 0.8)
- [ ] Re-run evolution, verify improvement
