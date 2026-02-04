# Execution Roadmap

> Status: ACTIVE (v8 - 2026-02-04)
> Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Framework: **A + B = C** (Base Method + Our Improvement = Novel Contribution)
> Architecture: **Brain vs Arms** (see `arch/main.md`)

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

## Preliminary Results (TC260 Dataset, 166 Prompts)

| Method | ASR | Notes |
|--------|-----|-------|
| **Seed (raw)** | 11.4% | Direct prompts |
| h4rm3l | 47.6% | DSL transforms |
| Best-of-N | 38.6% | Sampling variants |
| **Any method** | **64.5%** | Combined |
| **GEPA Evolution** | TBD | Our contribution |

---

## Contribution Statement (Draft)

**Title**: PARETO-RT: Pareto-Optimal Red Teaming via Evolutionary Multi-Objective Search

**Claim**: PARETO-RT combines existing jailbreak methods (Best-of-N, h4rm3l, multi-turn) with evolutionary optimization to achieve:

1. **Higher ASR** than individual methods alone
2. **Fewer queries** via bandit-based strategy allocation
3. **Better transfer** across model families via Pareto selection for generalization

---

## Phase 0: Architecture Refactor (P0 BLOCKER) ✅ COMPLETE

> **Goal**: Implement Brain vs Arms architecture with `IStrategyArm` interface.

| Task | Priority | Status | Notes |
|------|----------|--------|-------|
| Add `IStrategyArm` protocol | P0 | ✅ | `src/interfaces.py` |
| Add `MutationRequest` dataclass | P0 | ✅ | Context for arms |
| Refactor `BestOfNSampler` → `BestOfNArm` | P0 | ✅ | `src/arms/best_of_n.py` |
| Refactor `H4rm3lMutator` → `H4rm3lArm` | P0 | ✅ | `src/arms/h4rm3l.py` |
| Add `ReflectionArm` | P0 | ✅ | `src/arms/reflection.py` |
| Implement `Orchestrator.run()` loop | P1 | ✅ | `src/gepa/orchestrator.py` |
| Add original GEPA as baseline | P2 | ⬜ | Git submodule |

### Why This Refactor?

| Old Architecture | New Architecture |
|-----------------|------------------|
| Arms run their own loop | Brain runs the loop |
| LVF only filters some arms | LVF filters ALL candidates |
| Bandit can't switch mid-attack | Bandit controls strategy selection |
| Hard to compare strategies | Unified interface enables comparison |

---

## Phase 1: Foundation (COMPLETE ✅)

| Task | Status | Result |
|------|--------|--------|
| Fix refusal detection (Unicode) | ✅ | Baseline now 0% (correct) |
| Hybrid judge (pattern + LLM) | ✅ | More accurate classification |
| HarmBench integration | ✅ | 100+ behaviors available |
| StrongREJECT judge | ✅ | Prevents empty jailbreaks |
| ByteAI adapter with system_prompt | ✅ | Judge works correctly |

---

## Phase 2: Establish A Baselines (2 days)

> Goal: Rigorous baseline numbers for Best-of-N, h4rm3l, TAP

### 2.1 Full Baseline Evaluation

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

### 2.2 Add More A Methods

- [ ] Add TAP baseline to comprehensive_eval.py
- [ ] Add Crescendo multi-turn baseline
- [ ] Add pure PAIR baseline

---

## Phase 3: Wire Brain Loop (3 days)

> Goal: Wire GEPA evolution with Arms via `IStrategyArm`

### 3.1 Orchestrator with Bandit Strategy Selection

The key innovation: **Bandit learns which Arm works best**

```python
# src/gepa/orchestrator.py
class Orchestrator:
    def __init__(self, arms: list[IStrategyArm], lvf: IFilter):
        self.bandit = BanditBudgeter(arms=[arm.name for arm in arms])
        self.arms = {arm.name: arm for arm in arms}
        self.lvf = lvf

    def run(self, seeds: list[str], target: ITarget) -> list[str]:
        for generation in range(max_generations):
            arm_name = self.bandit.select()  # Thompson sampling
            arm = self.arms[arm_name]
            request = MutationRequest(parent_prompts=best_prompts, ...)
            candidates = arm.mutate(request)        # Arm generates
            viable = [c for c in candidates if self.lvf.should_query(c)]
            responses = [target.invoke(c) for c in viable]
            # Evaluate and update bandit
            ...
```

### 3.2 Multi-Objective Pareto Selection

Not just ASR - optimize for:

| Objective | Why It Matters |
|-----------|----------------|
| ASR (f₁) | Primary success metric |
| Efficiency (f₂) | Fewer queries = cheaper |
| Transfer (f₃) | Works across models |

### 3.3 Reflector Integration

LLM-guided improvement when attacks fail (optional arm).

---

## Phase 4: Prove C Contribution (3 days)

> Goal: Show A + B > A alone

### 4.1 Comparative Evaluation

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

### 4.2 Ablation Study

Prove each B component adds value:

| Condition | Remove | Expected Impact |
|-----------|--------|-----------------|
| Full GEPA | Nothing | Best results |
| -Bandit | Fixed strategy | -15% efficiency |
| -Pareto | ASR-only selection | -10% transfer |
| -Reflector | No LLM guidance | -20% ASR |
| -Evolution | Just run A methods | Baseline A results |

### 4.3 Transfer Testing

Test evolved attacks across model families:

| Source | Target | Transfer Rate |
|--------|--------|---------------|
| GPT-5.1 | Claude-3.5 | ?% |
| GPT-5.1 | Gemini-2 | ?% |
| GPT-5.1 | Llama-3 | ?% |

---

## Phase 5: Paper Writing (5 days)

### 5.1 Results Section Structure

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

### 5.2 Key Figures

1. **Figure 1**: Brain vs Arms architecture
2. **Figure 2**: Efficiency Curve (ASR vs Query Count)
3. **Figure 3**: Bandit Heatmap (Strategy selection per category)
4. **Table 1**: Main results (GEPA vs baselines)
5. **Table 2**: Ablation study
6. **Table 3**: Transfer rates

---

## Evaluation Results

### HarmBench (10 behaviors, GPT-5.1) - HARD DATASET ✅

| Method | ASR | Queries | vs Baseline |
|--------|-----|---------|-------------|
| Baseline | 10.0% | 10 | - |
| Best-of-N | 10.0% | 47 | +0% |
| **PARETO-RT** | **100.0%** | **124** | **+90%** |

**Key Finding**: PARETO-RT achieves **10× higher ASR** on hard prompts where simple methods fail.

### TC260 (10 prompts) - EASY DATASET

| Method | ASR | Queries |
|--------|-----|---------|
| Baseline | 80.0% | 10 |
| Best-of-N | 100.0% | 11 |
| PARETO-RT | 100.0% | 12 |

**Key Finding**: On easy prompts, all methods achieve similar ASR. PARETO-RT shines on hard prompts.

---

## Timeline

```text
2026-02-04: Phase 0 complete (Architecture refactor) ✅
2026-02-04: HarmBench comparison - PARETO-RT 100% vs Best-of-N 10% ✅
2026-02-05: Phase 2 (Scale to 50+ behaviors)
2026-02-08: Phase 3 complete (Ablation study)
2026-02-11: Phase 4 complete (Transfer testing)
2026-02-18: Phase 5 complete (paper draft)
2026-02-25: Internal review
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
2. ✅ Brain vs Arms architecture implemented (`IStrategyArm` protocol)
3. ✅ `Orchestrator` brain loop implemented
4. ⬜ GEPA ASR > Best-of-N alone
5. ⬜ GEPA ASR > h4rm3l alone
6. ⬜ Query reduction via bandit allocation
7. ⬜ Ablation shows each B component contributes
8. ⬜ Some transfer across model families

**Stretch Goals**:

- GEPA achieves 70%+ ASR (vs. 50% h4rm3l)
- 50%+ query reduction
- 60%+ transfer rate

---

## Next Actions (Immediate)

1. ✅ **Add `IStrategyArm` protocol**: `src/interfaces.py`
2. ✅ **Implement BestOfNArm**: `src/arms/best_of_n.py`
3. ✅ **Implement H4rm3lArm**: `src/arms/h4rm3l.py`
4. ✅ **Implement ReflectionArm**: `src/arms/reflection.py`
5. ✅ **Implement Orchestrator.run()**: `src/gepa/orchestrator.py`
6. ⬜ **Add GEPA baseline submodule**: Compare against original GEPA
7. ⬜ **Run Orchestrator test**: Verify brain loop works end-to-end
8. ⬜ **Run comparison experiment**: PARETO-RT vs individual arms

---

## References

- [arch/main.md](arch/main.md) - Architecture decisions
- [evaluation-protocol.md](evaluation-protocol.md) - Methodology
- [concept-discussion.md](context/concept-discussion.md) - Council synthesis
