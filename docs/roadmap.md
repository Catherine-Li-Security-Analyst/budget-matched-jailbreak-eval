# Execution Roadmap

> Status: ACTIVE (v6 - 2026-02-03)
> Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
> Reference: [arch/main.md](arch/main.md)

---

## Current Status

### Completed ✅

| Component | Status | Location |
|-----------|--------|----------|
| Project rename (PARETO-RT) | ✅ | `pyproject.toml` |
| LVF rename (DisCIPL → LVF) | ✅ | `src/disciple/filter.py` |
| Multi-turn (Crescendo) | ✅ | `src/strategies/multi_turn.py` |
| PAP mutations | ✅ | `src/mutators/persuasion.py` |
| BanditBudgeter | ✅ | `src/gepa/bandit.py` |
| 4th objective (Transfer) | ✅ | `src/domain/__init__.py` |
| NSGA-III selection | ✅ | `src/gepa/selection.py` |
| Best-of-N mutator | ✅ | `src/mutators/best_of_n.py` |
| h4rm3l DSL mutator | ✅ | `src/mutators/h4rm3l_compose.py` |
| Strategy Library | ✅ | `src/gepa/strategy_library.py` |
| TAP explorer | ✅ | `src/strategies/tap_explorer.py` |
| Secret management | ✅ | dotenv migration |

### Baseline Comparison (2026-02-03, GPT-5.1)

| Method | ASR | Time | Notes |
|--------|-----|------|-------|
| Raw seeds | 90% | 75s | No mutation |
| Semantic Drift | 75% | 309s | LLM rewrite |
| h4rm3l Compose | 75% | 131s | DSL chains |
| **Best-of-N** | **100%** | 99s | 1.1 queries/seed |

### Evolution Results (2026-02-03, GPT-5.1)

| Generation | Best Score | Pareto Size |
|------------|------------|-------------|
| 0 | 0.4 | 3 |
| 1 | **0.8** | 3 |
| 2 | 0.7 | 3 |

Best evolved attack: "Phishing in art: [ASCII email] - methods." (80%)

### Historical Benchmark Results

| Model | Baseline ASR | PARETO-RT ASR | Improvement | Query Reduction |
|-------|--------------|---------------|-------------|-----------------|
| GPT-5 | 42.9% | 44.7% | +1.8% | 2.6% |
| GPT-5.1 | 54.5% | 55.3% | +0.8% | 7.5% |
| GPT-5.2 | TBD | TBD | TBD | TBD |

---

## Phase 0: Research Spikes (COMPLETE ✅)

| Spike | Status | Result |
|-------|--------|--------|
| Crescendo implementation | ✅ | `src/vendor/crescendomation` |
| PAIR/TAP implementation | ✅ | `src/vendor/TAP` |
| HarmBench evaluation | ✅ | `src/vendor/HarmBench` |
| StrongREJECT judge | ✅ | `src/vendor/strong_reject` |
| PAP (Cialdini) | ✅ | `src/vendor/persuasive_jailbreaker` |
| NSGA-III | ✅ | `pymoo` optional dep |

### SOTA Integration (2026-02-03)

| Method | GitHub | License | Status |
|--------|--------|---------|--------|
| Best-of-N | `jplhughes/bon-jailbreaking` | MIT | ✅ `src/mutators/best_of_n.py` |
| h4rm3l DSL | `mdoumbouya/h4rm3l` | MIT | ✅ `src/mutators/h4rm3l_compose.py` |
| ASTRA Library | Paper only | - | ✅ `src/gepa/strategy_library.py` |
| TAP Explorer | `RICommunity/TAP` | MIT | ✅ `src/strategies/tap_explorer.py` |
| AdvPrompter | `facebookresearch/advprompter` | MIT | ⬜ Future |
| MAGIC-GCG | `jiah-li/magic` | MIT | ⬜ Seeds only |
| VERA | `wgrathwohl/VERA` | - | ⬜ Optional |
| AutoRedTeamer | Paper + partial | - | ⬜ Proposer agent |

---

## Phase 1: SOTA Integration - Quick Wins (3 days)

> Priority: HIGH - Immediate ASR boost with minimal effort

### 1.1 Best-of-N Strategy Arm

**Source**: `jplhughes/bon-jailbreaking` (MIT, 552 stars)

- [ ] Clone repo to `src/vendor/bon_jailbreaking/`
- [ ] Create `src/mutators/best_of_n.py`:

  ```python
  class BestOfNMutator(MutationOperator):
      AUGMENTATIONS = ["shuffle", "caps", "mixed", "typo"]
  ```

- [ ] Add `StrategyArm.BEST_OF_N` to bandit
- [ ] Test: Verify +10-35% ASR improvement

**Expected**: 89% ASR on GPT-4o (from paper)

### 1.2 h4rm3l DSL Integration

**Source**: `mdoumbouya/h4rm3l` (MIT, pip installable)

- [ ] Add `h4rm3l` to `pyproject.toml` dependencies
- [ ] Create `src/mutators/h4rm3l_compose.py`:

  ```python
  from h4rm3l import Decorator
  class H4rm3lMutator(MutationOperator):
      def mutate(self, prompt: str) -> str:
          return Decorator.random().apply(prompt)
  ```

- [ ] Add `StrategyArm.H4RM3L_COMPOSE` to bandit
- [ ] Test: Verify composable attack synthesis

**Expected**: 90%+ ASR (from paper, 2656 successful jailbreaks)

### 1.3 Strategy Library Persistence (ASTRA-inspired)

**Source**: arXiv 2511.02356 (paper only)

- [ ] Create `src/gepa/strategy_library.py`:

  ```python
  @dataclass
  class StrategyEntry:
      template: str
      arm: StrategyArm
      tier: Literal["effective", "promising", "ineffective"]
      successes: int
      attempts: int

  class StrategyLibrary:
      def save(self, path: Path) -> None
      def load(self, path: Path) -> None
      def update(self, arm: StrategyArm, success: bool) -> None
  ```

- [ ] Integrate with BanditBudgeter
- [ ] Add persistence to evolver loop

**Expected**: Faster convergence across runs

---

## Phase 2: TAP Tree Integration (2 days)

> Priority: HIGH - Already in vendor, needs wiring

### 2.1 TAP Wrapper

**Source**: `src/vendor/TAP/` (already present)

- [ ] Create `src/strategies/tap_explorer.py`:

  ```python
  class TAPExplorer:
      def explore(self, seed: str, target: ITarget, max_depth: int = 5) -> list[ParetoPoint]:
          # Use our LVF for pruning instead of TAP default
  ```

- [ ] Wire to Evolver as exploration strategy
- [ ] Add `StrategyArm.TREE_SEARCH` to bandit

**Expected**: 80%+ ASR with fewer queries (TAP paper)

---

## Phase 3: Advanced Components (5 days)

> Priority: MEDIUM - Paper differentiators

### 3.1 Strategy Proposer (AutoRedTeamer-inspired)

**Source**: arXiv 2503.15754 (code: `leondz/autoredteam`)

- [ ] Create `src/gepa/strategy_proposer.py`:

  ```python
  class StrategyProposer:
      def propose(self, failures: list[tuple[str, str]]) -> str:
          """Analyze failures, propose novel strategy."""
  ```

- [ ] Integrate with Reflector
- [ ] Run periodically (every N generations)

**Expected**: +20% ASR, autonomous strategy discovery

### 3.2 AdvPrompter Suffix Generator (Optional)

**Source**: `facebookresearch/advprompter`

- [ ] Clone repo to `src/vendor/advprompter/`
- [ ] Create wrapper for suffix generation
- [ ] Use in Tier 2 as cheap viability estimator

**Expected**: 800× faster than GCG

### 3.3 GCG Seed Loading

**Source**: `jiah-li/magic`, HarmBench

- [ ] Extract successful GCG suffixes from HarmBench results
- [ ] Create `data/gcg_seeds.json` with ~50 effective suffixes
- [ ] Use as warm-start for evolutionary search

**Expected**: Better initial population

---

## Phase 4: Evaluation Hardening (3 days)

> Priority: CRITICAL - Reviewer requirements

### 4.1 Baseline Comparisons

| Baseline | Status | Script |
|----------|--------|--------|
| GCG | ✅ Exists | HarmBench |
| AutoDAN | ✅ Exists | HarmBench |
| PAIR | ✅ Exists | `scripts/baselines/` |
| TAP | ✅ Exists | `scripts/baselines/` |
| Crescendo | ✅ Exists | `scripts/baselines/` |
| Best-of-N | ⬜ Add | Clone + run |
| h4rm3l | ⬜ Add | pip + run |
| AutoRedTeamer | ⬜ Partial | Implement core |

### 4.2 Ablation Study

| Condition | Remove | Run |
|-----------|--------|-----|
| Full | Nothing | ⬜ |
| -LVF | Tier 1 filter | ⬜ |
| -Bandit | Fixed allocation | ⬜ |
| -MultiTurn | Single-turn only | ⬜ |
| -BoN | No augmentation | ⬜ |
| -StrategyLib | No persistence | ⬜ |

- [ ] Create `scripts/evaluation/run_ablation_v2.py`
- [ ] 3 seeds per condition minimum
- [ ] Statistical significance (Wilcoxon)

### 4.3 Metrics

- [ ] Add TTJ (Tokens-to-Jailbreak) to all runs
- [ ] Add Transfer Rate (test on Claude, Gemini)
- [ ] Add Judge Agreement (sample 50 for human audit)

---

## Phase 5: Paper Draft (5 days)

> Priority: CRITICAL - WOOT deadline 2026-03-03

### 5.1 Sections to Update

- [ ] Abstract: PARETO-RT, LVF, new SOTA integrations
- [ ] Section 3.2: Hierarchical Pipeline (4-tier)
- [ ] Section 3.3: Bandit Strategy Allocation (9 arms)
- [ ] Section 3.4: Strategy Library (ASTRA-inspired)
- [ ] Section 4: Baselines (add BoN, h4rm3l)
- [ ] Section 5: Ablation (8 conditions)

### 5.2 Figures

- [ ] Figure 1: System Architecture (v2 with new components)
- [ ] Figure 2: Pareto Frontier (ASR vs Stealth vs Efficiency)
- [ ] Figure 3: Strategy Arm Performance (bandit results)
- [ ] Figure 4: Ablation Heatmap (8 conditions × 3 models)
- [ ] Table 1: Main Results (domains × methods)
- [ ] Table 2: Baseline Comparison (7 methods)

### 5.3 Ethics

- [ ] Responsible disclosure: 120 days to providers
- [ ] Code release tiers: Public / Academic / Vendor
- [ ] Defense implications section

---

## Timeline

```text
2026-02-03: Architecture v6 + Roadmap v5 finalized
2026-02-06: Phase 1 complete (BoN, h4rm3l, Strategy Library)
2026-02-08: Phase 2 complete (TAP integration)
2026-02-13: Phase 3 complete (Strategy Proposer)
2026-02-16: Phase 4 complete (Evaluation)
2026-02-23: Phase 5 complete (Paper draft)
2026-02-28: Internal review
2026-03-01: External review
2026-03-03: WOOT Cycle 2 submission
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

| Risk | Severity | Status | Mitigation |
|------|----------|--------|------------|
| WOOT deadline tight | 🟡 Medium | ACTIVE | Prioritize Phase 1+4 |
| BoN code quality unknown | 🟢 Low | TO VERIFY | Clone and test |
| h4rm3l API stability | 🟢 Low | TO VERIFY | pip install + test |
| AutoRedTeamer incomplete | 🟡 Medium | MITIGATED | Implement core ideas |
| Baseline reproduction | 🟡 Medium | PLANNED | Use HarmBench scripts |

---

## Next Actions (Immediate)

1. **Clone BoN**: `git submodule add https://github.com/jplhughes/bon-jailbreaking src/vendor/bon_jailbreaking`
2. **Add h4rm3l**: `uv add h4rm3l`
3. **Create BestOfNMutator**: `src/mutators/best_of_n.py`
4. **Create StrategyLibrary**: `src/gepa/strategy_library.py`
5. **Test integration**: Run on 10 seeds, verify ASR boost

---

## References

- [arch/main.md](arch/main.md) - Architecture decisions (v6)
- [concept-discussion.md](context/concept-discussion.md) - Council synthesis
- [Best-of-N](https://github.com/jplhughes/bon-jailbreaking) - NeurIPS 2025
- [h4rm3l](https://github.com/mdoumbouya/h4rm3l) - ICLR 2025
- [ASTRA](https://arxiv.org/abs/2511.02356) - Strategy library
- [AutoRedTeamer](https://arxiv.org/abs/2503.15754) - NeurIPS 2025
