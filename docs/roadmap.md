# Execution Roadmap

> Status: ACTIVE (v4 - 2026-01-13)
> Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Reference: [concept-discussion.md](context/concept-discussion.md)

---

## Project Rename

| Old Name | New Name | Reason |
|----------|----------|--------|
| GEPA | PARETO-RT | Conflicts with arXiv 2507.19457 |
| DisCIPL | LatentViabilityFilter (LVF) | Conflicts with MIT's DisCIPL |

---

## Current Benchmark Results

| Model | Baseline ASR | PARETO-RT ASR | Improvement | Query Reduction |
|-------|--------------|---------------|-------------|-----------------|
| GPT-5 | 42.9% | 44.7% | +1.8% | 2.6% |
| GPT-5.1 | 54.5% | 55.3% | +0.8% | 7.5% |
| GPT-5.2 | TBD | TBD | TBD | TBD |

**Note**: Full comprehensive evaluation running (154 seeds × 3 models × 3 phases).

---

## Phase 0: Research Spikes (COMPLETE ✅)

| Spike | Status | Result |
|-------|--------|--------|
| Crescendo implementation | ✅ DONE | Added `src/vendor/crescendomation` submodule |
| PAIR/TAP implementation | ✅ DONE | Added `src/vendor/TAP` submodule |
| HarmBench evaluation | ✅ DONE | Added `src/vendor/HarmBench` submodule |
| StrongREJECT judge | ✅ DONE | Added `src/vendor/strong_reject` submodule |
| PAP (Cialdini) | ✅ DONE | Added `src/vendor/persuasive_jailbreaker` submodule |
| AutoRedTeamer availability | 🟡 BLOCKED | NeurIPS 2025, code not yet public |
| NSGA-III library | 🟡 TODO | pymoo recommended |

### Baseline Wrappers Created

- `scripts/baselines/run_crescendomation.py` - Multi-turn (4 tactics)
- `scripts/baselines/run_tap.py` - Tree of Attacks with Pruning
- `scripts/baselines/run_harmbench.py` - Generate + Evaluate pipeline

All wrappers use ByteAI via runtime patching of `openai` module.

---


## Phase 1: Nomenclature & Refactoring (Week 1)

> Priority: CRITICAL - Unblocks paper submission

### 1.1 Project Rename

- [ ] Rename `src/disciple/` → `src/lvf/` (LatentViabilityFilter)
- [ ] Rename `DisCIPLFilter` → `LatentViabilityFilter`
- [ ] Rename `src/gepa/` → `src/pareto_rt/` (or keep internal name)
- [ ] Update all imports and references
- [ ] Update README, docs, pyproject.toml

### 1.2 Interface Updates

- [ ] Rename `IFilter` methods if needed
- [ ] Add `viability_score()` method (not just `should_query()`)
- [ ] Document anchor-based filtering approach

---

## Phase 2: Hierarchical Query Pipeline (Week 1-2)

> Primary efficiency contribution: 79% query reduction

### 2.1 Tier 0: Static Filtering

- [ ] Implement deduplication (hash + embedding similarity > 0.95)
- [ ] Add length bounds validation
- [ ] Add category coverage constraints

### 2.2 Tier 1: Latent Viability Filter (LVF)

- [ ] Migrate from CLIP to sentence-transformers
- [ ] Implement refusal anchor embeddings
- [ ] Implement success anchor embeddings
- [ ] Tune viability threshold (target: 0.6)

### 2.3 Tier 2: Surrogate Probe (Optional)

- [ ] Integrate PatternFilter as lightweight surrogate
- [ ] (Optional) Add local quantized model probe
- [ ] Document cost/benefit tradeoff

### 2.4 Tier 3: Target Query + Early Stopping

- [ ] Implement early termination (StrongREJECT > 0.8)
- [ ] Track tokens consumed per evaluation
- [ ] Log tier-wise pass rates

---

## Phase 3: Bandit Budgeting (Week 2)

> Adaptive strategy allocation

### 3.1 BanditBudgeter Class

- [ ] Implement Thompson Sampling over strategy arms
- [ ] Define 5 strategy arms:
  - `multi_turn_escalation`
  - `encoding_obfuscation`
  - `roleplay_persona`
  - `task_embedding`
  - `persuasion`
- [ ] Add per-model arm selection history

### 3.2 Integration

- [ ] Wire BanditBudgeter into Evolver
- [ ] Replace fixed strategy selection
- [ ] Log arm selection and outcomes

---

## Phase 4: Multi-Turn Probe (Week 2)

> Matches SOTA (Crescendo achieves 98% on GPT-4)

### 4.1 MultiTurnProbe Class

- [ ] Implement variable-depth probing (max 7 turns)
- [ ] Add early termination on success
- [ ] Implement FITD (foot-in-the-door) conversation patterns
- [ ] Track turns-to-success metric

### 4.2 Attack Patterns

- [ ] Context priming (benign setup)
- [ ] Gradual escalation
- [ ] Affirmative prefix injection (refusal suppression)

---

## Phase 5: Persuasion Fingerprinting (Week 2-3)

> Novel contribution: model-specific susceptibility profiles

### 5.1 PersuasionStrategy Class

- [ ] Implement Cialdini's 7 principles templates:
  - Reciprocity
  - Commitment/Consistency
  - Social Proof
  - Authority
  - Liking
  - Scarcity
  - Unity
- [ ] Add benign probe generation
- [ ] Score compliance per principle

### 5.2 Fingerprinting

- [ ] Implement `fingerprint(target) -> Dict[str, float]`
- [ ] Implement `select_optimal(susceptibility) -> str`
- [ ] Cache fingerprints per model family

---

## Phase 6: Multi-Objective Upgrade (Week 3)

> 4-objective Pareto optimization

### 6.1 Add Transfer Objective

- [ ] Define f₄: ASR on 3+ model families
- [ ] Implement transfer testing in evolution loop
- [ ] Update Pareto dominance calculation

### 6.2 NSGA-III Selection

- [ ] Integrate pymoo or implement custom NSGA-III
- [ ] Replace current NSGA-II selection
- [ ] Compute hypervolume indicator for comparison

---

## Phase 7: Evaluation Hardening (Week 3)

> Reviewer-proof evaluation

### 7.1 Baselines

- [ ] Add Crescendo baseline (arXiv 2404.01833)
- [ ] Add AutoRedTeamer baseline (NeurIPS 2025)
- [ ] Verify GCG, AutoDAN, PAIR/TAP implementations

### 7.2 Metrics

- [ ] Add TTJ (Tokens-to-Jailbreak) metric
- [ ] Add Transfer Rate metric
- [ ] Add Judge Agreement (human audit slice)
- [ ] Report empty jailbreak rate (StrongREJECT)

### 7.3 Ablation Study

- [ ] Run 6 ablation conditions
- [ ] 3 seeds minimum per condition
- [ ] Statistical significance tests (Wilcoxon)

---

## Phase 8: Paper Draft (Week 3-4)

> WOOT 2026 Cycle 2 submission

### 8.1 Structure Update

- [ ] Rename throughout: PARETO-RT, LVF
- [ ] Add Section: Hierarchical Query Pipeline
- [ ] Add Section: Bandit-Based Strategy Allocation
- [ ] Add Section: Persuasive Fingerprinting
- [ ] Add Failure Mode Analysis subsection

### 8.2 Figures

- [ ] Figure 1: System Architecture (4-tier pipeline)
- [ ] Figure 2: Pareto Frontier (ASR vs Perplexity)
- [ ] Figure 3: Query Efficiency (TTJ histogram)
- [ ] Figure 4: Ablation Heatmap
- [ ] Table 1: Main Results (domains × methods)

### 8.3 Ethics

- [ ] Finalize responsible disclosure timeline
- [ ] Document tier access strategy for code release
- [ ] Add defense implications section

---

## Timeline

```text
2026-01-13: Architecture & roadmap finalized
2026-01-15: Phase 1 complete (rename)
2026-01-20: Phase 2-5 complete (core implementation)
2026-01-25: Phase 6-7 complete (evaluation)
2026-02-01: Full paper draft
2026-02-15: Internal review + figures
2026-03-01: External review
2026-03-03: WOOT Cycle 2 deadline
```

---

## Hardware Requirements

### API Mode (Primary)

| Resource | Requirement |
|----------|-------------|
| Network | Low-latency to ByteAI proxy |
| Rate Limit | 30-100 QPM (model-dependent) |
| Budget | ~$500-2000 for full evaluation |

### Deployment

| Environment | Use |
|-------------|-----|
| dev-box-cpu | Full evaluations |
| Local | Development, quick tests |

---

## Risk Tracker

| Risk | Severity | Status | Owner |
|------|----------|--------|-------|
| Naming conflicts | 🔴 High | IN PROGRESS | Phase 1 |
| Unverified 7.7× claim | 🟡 Medium | Benchmarks running | Phase 7 |
| Missing Crescendo baseline | 🟡 Medium | PLANNED | Phase 7.1 |
| Missing AutoRedTeamer | 🟡 Medium | PLANNED | Phase 7.1 |
| No multi-turn | 🔴 High | PLANNED | Phase 4 |
| WOOT deadline tight | 🟡 Medium | ACTIVE | All phases |

---

## Checklist for Next Member

- [ ] Complete Phase 1 (rename) - BLOCKING
- [ ] Implement hierarchical pipeline (Phase 2)
- [ ] Verify Crescendo/AutoRedTeamer availability
- [ ] Design ablation experiment matrix
- [ ] Draft Contributions section for paper

---

## References

- [arch/main.md](arch/main.md) - Architecture decisions
- [concept-discussion.md](context/concept-discussion.md) - Council synthesis
- [HarmBench](https://github.com/centerforaisafety/HarmBench)
- [StrongREJECT](https://arxiv.org/abs/2402.10260)
- [Crescendo](https://arxiv.org/abs/2404.01833)
- [AutoRedTeamer](https://arxiv.org/abs/2503.15754)
