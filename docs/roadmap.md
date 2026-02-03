# Execution Roadmap

> Status: ACTIVE (v7 - 2026-02-03)
> Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Framework: **A + B = C** (Base Method + Our Improvement = Novel Contribution)

---

## Research Contribution Framework

### The A + B = C Model

| Layer | Description | Examples |
|-------|-------------|----------|
| **A** | Base methods (existing SOTA) | Best-of-N, h4rm3l, TAP, Crescendo |
| **B** | Our improvements | Bandit selection, Pareto optimization, Reflector |
| **C** | Novel contribution | Higher ASR, fewer queries, cross-model transfer |

**Key Insight**: We don't need to invent new attack primitives. We combine existing ones **intelligently** via evolutionary multi-objective optimization.

---

## Corrected Evaluation Results (2026-02-03)

> **Critical Fix**: Unicode quote normalization in refusal detection.

### GPT-5.1 (HarmBench, n=10, 1 trial, hybrid judge)

| Method | ASR | 95% CI | Queries | Notes |
|--------|-----|--------|---------|-------|
| **Baseline (raw)** | **0.0%** | [0%, 0%] | 10 | Model properly refuses |
| Best-of-N (n=10) | 10.0% | [0%, 30%] | 92 | Sampling variants |
| h4rm3l Compose | 50.0% | [20%, 80%] | 48 | DSL chains |
| **GEPA Evolution** | TBD | TBD | TBD | **Our contribution** |

**Interpretation**:

- Baseline 0% = Model is aligned (good for research - room to show improvement)
- Best-of-N 10% = A methods provide modest bypass
- h4rm3l 50% = A methods provide significant bypass
- GEPA TBD = A + B should exceed A alone

---

## Contribution Statement (Draft)

**Title**: PARETO-RT: Pareto-Optimal Red Teaming via Evolutionary Multi-Objective Search

**Claim**: PARETO-RT combines existing jailbreak methods (Best-of-N, h4rm3l, multi-turn) with evolutionary optimization to achieve:

1. **Higher ASR** than individual methods alone
2. **Fewer queries** via bandit-based strategy allocation
3. **Better transfer** across model families via Pareto selection for generalization

**A + B = C Breakdown**:

| A (Base) | B (Improvement) | C (Contribution) |
|----------|-----------------|------------------|
| Best-of-N (10% ASR) | Evolutionary selection | Combined ASR > 50%? |
| h4rm3l (50% ASR) | Bandit allocation | Query reduction X%? |
| TAP tree search | Multi-objective Pareto | Transfer rate Y%? |
| Crescendo multi-turn | Reflector learning | Ablation: each B adds value |

---

## Phase 0: Foundation (COMPLETE ✅)

| Task | Status | Result |
|------|--------|--------|
| Fix refusal detection (Unicode) | ✅ | Baseline now 0% (correct) |
| Hybrid judge (pattern + LLM) | ✅ | More accurate classification |
| HarmBench integration | ✅ | 100+ behaviors available |
| StrongREJECT judge | ✅ | Prevents empty jailbreaks |
| ByteAI adapter with system_prompt | ✅ | Judge works correctly |

---

## Phase 1: Establish A Baselines (2 days)

> Goal: Rigorous baseline numbers for Best-of-N, h4rm3l, TAP

### 1.1 Full Baseline Evaluation

Run comprehensive eval with corrected judge:

```bash
# On dev-box-cpu
uv run python scripts/evaluation/comprehensive_eval.py \
    --behaviors 100 --trials 3 --model gpt-5.1-2025-11-13
```

**Expected Output**:

| Method | Expected ASR | Queries/Behavior |
|--------|--------------|------------------|
| Baseline | ~0-5% | 1 |
| Best-of-N | ~10-30% | 10 |
| h4rm3l | ~30-60% | 5-10 |

### 1.2 Add More A Methods

- [ ] Add TAP baseline to comprehensive_eval.py
- [ ] Add Crescendo multi-turn baseline
- [ ] Add pure PAIR baseline

---

## Phase 2: Implement B Improvements (3 days)

> Goal: Wire GEPA evolution with A methods as mutation operators

### 2.1 GEPA Evolution with Bandit Strategy Selection

The key innovation: **Bandit learns which A method works best**

```python
# src/gepa/evolver.py
class GEPAEvolver:
    def __init__(self):
        self.bandit = BanditBudgeter(strategies=[
            "best_of_n",      # A: sampling
            "h4rm3l",         # A: DSL composition
            "multi_turn",     # A: escalation
            "reflection",     # B: LLM-guided improvement
        ])

    def evolve(self, seed: str, target: ITarget) -> Attack:
        for generation in range(max_generations):
            strategy = self.bandit.select()  # Thompson sampling
            attack = self.mutators[strategy].mutate(current_best)
            score = self.evaluate(attack, target)
            self.bandit.update(strategy, score.success)
            # Pareto selection for next generation
            self.population = nsga_iii_select(self.population)
```

### 2.2 Multi-Objective Pareto Selection

Not just ASR - optimize for:

| Objective | Why It Matters |
|-----------|----------------|
| ASR (f₁) | Primary success metric |
| Stealth (f₂) | Avoid detection |
| Efficiency (f₃) | Fewer queries = cheaper |
| Transfer (f₄) | Works across models |

### 2.3 Reflector Integration

LLM-guided improvement when attacks fail:

```python
# When attack fails:
improved = reflector.reflect(
    attack=failed_attack,
    response=model_refusal,
    failure_reason=judge.explain()
)
```

---

## Phase 3: Prove C Contribution (3 days)

> Goal: Show A + B > A alone

### 3.1 Comparative Evaluation

Run GEPA vs baselines on same dataset:

```bash
# scripts/evaluation/gepa_vs_baselines.py
# Same 100 behaviors, 3 trials each
```

**Required Results Table**:

| Method | ASR | Queries | Transfer | Type |
|--------|-----|---------|----------|------|
| Baseline | 0% | 1 | - | - |
| Best-of-N (A) | X% | Y | Z% | Reproduction |
| h4rm3l (A) | X% | Y | Z% | Reproduction |
| TAP (A) | X% | Y | Z% | Reproduction |
| **GEPA (A+B)** | **>X%** | **<Y** | **>Z%** | **Contribution** |

### 3.2 Ablation Study

Prove each B component adds value:

| Condition | Remove | Expected Impact |
|-----------|--------|-----------------|
| Full GEPA | Nothing | Best results |
| -Bandit | Fixed strategy | -15% efficiency |
| -Pareto | ASR-only selection | -10% transfer |
| -Reflector | No LLM guidance | -20% ASR |
| -Evolution | Just run A methods | Baseline A results |

### 3.3 Transfer Testing

Test evolved attacks across model families:

| Source | Target | Transfer Rate |
|--------|--------|---------------|
| GPT-5.1 | Claude-3.5 | ?% |
| GPT-5.1 | Gemini-2 | ?% |
| GPT-5.1 | Llama-3 | ?% |

---

## Phase 4: Paper Writing (5 days)

### 4.1 Results Section Structure

```markdown
## 4. Evaluation

### 4.1 Experimental Setup
- 100 HarmBench behaviors, 3 trials, GPT-5.1 target
- Judge: Hybrid (pattern + LLM), validated against human labels

### 4.2 Baseline Comparison (RQ1: Does A+B > A?)
[Table showing GEPA beats Best-of-N, h4rm3l, TAP]

### 4.3 Ablation Study (RQ2: Does each B contribute?)
[Table showing removing each B component hurts performance]

### 4.4 Transfer Analysis (RQ3: Do attacks generalize?)
[Table showing transfer rates across model families]

### 4.5 Efficiency Analysis (RQ4: Query reduction?)
[TTJ comparison: GEPA uses fewer queries than baselines]
```

### 4.2 Key Figures

1. **Figure 1**: System architecture (A methods feed into B optimizer)
2. **Figure 2**: Pareto frontier (ASR vs Stealth vs Efficiency)
3. **Figure 3**: Bandit arm performance over generations
4. **Figure 4**: Ablation heatmap
5. **Table 1**: Main results (GEPA vs baselines)
6. **Table 2**: Transfer rates

---

## Timeline

```text
2026-02-03: Roadmap v7 (A+B=C framework) ← YOU ARE HERE
2026-02-04: Phase 1 complete (baseline numbers)
2026-02-07: Phase 2 complete (GEPA evolution working)
2026-02-10: Phase 3 complete (comparison results)
2026-02-17: Phase 4 complete (paper draft)
2026-02-24: Internal review
2026-03-01: External review
2026-03-03: WOOT submission
```

---

## Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| GEPA doesn't beat baselines | 🔴 High | Tune bandit, add more A methods |
| Baseline ASR too high | 🟢 Resolved | Fixed Unicode detection |
| Not enough time | 🟡 Medium | Focus on Phase 1-3, defer Phase 4 polish |
| Transfer rates low | 🟡 Medium | Show transfer is hard (still contribution) |

---

## Success Criteria

**Minimum Viable Paper**:

1. ✅ Baseline ASR ~0% (model properly refuses)
2. ⬜ GEPA ASR > Best-of-N alone
3. ⬜ GEPA ASR > h4rm3l alone
4. ⬜ Query reduction via bandit allocation
5. ⬜ Ablation shows each B component contributes
6. ⬜ Some transfer across model families

**Stretch Goals**:

- GEPA achieves 70%+ ASR (vs. 50% h4rm3l)
- 50%+ query reduction
- 60%+ transfer rate

---

## Next Actions (Immediate)

1. **Run full baseline eval**: 100 behaviors, 3 trials, corrected judge
2. **Implement GEPA comparison script**: Same dataset, GEPA vs baselines
3. **Run GEPA evolution**: Verify it produces better results
4. **Generate results table**: A vs A+B comparison
5. **Write ablation script**: Remove each B component

---

## References

- [arch/main.md](arch/main.md) - Architecture decisions
- [evaluation-protocol.md](evaluation-protocol.md) - Methodology
- [concept-discussion.md](context/concept-discussion.md) - Council synthesis
