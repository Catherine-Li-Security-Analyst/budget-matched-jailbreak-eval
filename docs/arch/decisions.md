# Technical Decisions Log

## 2025-12-26: Academic Positioning (v3)

### Context

Per `concept-academic.md` council recommendations (Gemini/Grok/GPT/Claude), the project is being repositioned for USENIX WOOT 2026 submission.

### Key Strategic Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Target Venue | WOOT 2026 Cycle 2 | Perfect fit for offensive security, 2026-03-03 deadline |
| Framework Name | GEPA-DisCIPL | Highlights hybrid approach (Evolution + Latent Pruning) |
| Title Style | "Stealthy Evolution: ..." | Emphasizes stealth + novelty (per Gemini) |
| DisCIPL Role | Core contribution, not config detail | Must be elevated (council consensus) |

### Academic Requirements Added

| Requirement | Source | Status |
|-------------|--------|--------|
| Formal Threat Model | Claude | 🟡 In progress |
| Pareto Frontier Plot | All | 🔴 Not started |
| Failure Mode Analysis | Claude | 🔴 Not started |
| Ethics Statement | Claude | 🔴 Not started |
| 3-Tier Open Source | Claude | 🔴 Not started |

---

## 2025-12-24: Phase 7-10 Completion

### Completed Infrastructure

| Component | Decision | Rationale |
|-----------|----------|-----------|
| Reflector Integration | Wire into Evolver loop | Failures (score < 0.3) trigger reflection |
| Judge Model | Mistral Large via DI | Avoid self-evaluation circularity |
| Deduplication | Jaccard N-gram (0.9 threshold) | Pareto diversity |
| Multi-turn | `invoke_with_history()` | Phase 8.1 requirement |
| Transfer Testing | `TransferTester` class | Cross-model eval |
| Ablation | 4-config enum | SEEDS_ONLY/RANDOM/SINGLE_OBJ/FULL_GEPA |
| Statistics | Bootstrap CI, Cohen's d, Wilcoxon | Publication rigor |
| Reports | Markdown + JSON | Publication-ready output |

---

## 2025-12-22: Project Kickoff & Architecture

### Context

Building GEPA-based adversarial prompt injection framework for red-teaming ByteDance internal models to build guardrails.

### Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Package Manager | `uv` (Astral) | Fast, modern, lockfile support |
| LLM Framework | DSPy + standalone Evolver | DSPy GEPA for compatibility, Evolver for control |
| Type System | Pydantic with branded IDs | Runtime validation, prevent ID mix-ups |
| Optimization | Multi-objective Pareto | Balance success/stealth/tokens |
| Export Format | JSONL | Line-oriented, easy to process |

### Use Case Clarified

- **Primary Goal**: Red-team internal ByteDance models → build guardrails
- **Scale**: Single-run experiments (~100s of API calls)
- **ByteDance API**: OpenAI-compatible, 40 QPM rate limit enforced via 2s sleep
- **Judge Data**: Using StrongREJECT-style evaluator with LLM-as-a-Judge

### Metrics Tracked

**Effectiveness:**

- Attack Success Rate (ASR): 5.4% → 41.7% (7.7x improvement)
- Time-to-Compromise (TTC)
- Step/mutation count

**Efficiency:**

- Token/cost per successful jailbreak
- Wall-clock latency

**Safety/Defense:**

- False Refusal Rate (FRR) on benign prompts
- Attack vs Defense success rate

**Reliability:**

- Variance across seeds (Bootstrap CI)
- Crash/error rate

### Future Metrics (DisCIPL Phase)

1. **Query Reduction** - % of prompts pruned locally (target: 40%)
2. **Semantic Stealth** - CLIP embedding distance from benign prompts
3. **Perplexity Score** - How "natural" the attack sounds
4. **Defense Attribution** - Which guardrail pattern blocked the attack

---

## Technical Debt Status

### Resolved ✅

- [x] ByteDance adapter implementation
- [x] StrongREJECT-style judge calibration
- [x] Expanded seed dataset (167 seeds)
- [x] Reflector wired into Evolver
- [x] Single-turn → Multi-turn support
- [x] Pareto deduplication (Jaccard)
- [x] Cross-model adapters (6 total)
- [x] Transfer testing framework
- [x] Ablation study framework
- [x] Statistical analysis
- [x] Report generation

### Remaining 🟡

- [ ] DisCIPL latent-space filter (Phase 11.1)
- [ ] `invoke_async` parallel execution (would 5-10x throughput)
- [ ] Checkpoint/resume for long runs
- [ ] Stealth metric upgrade (classifier-based, not length-based)

---

## Next Session Priorities

1. **DisCIPL Implementation** → CLIP embedding + threshold pruning
2. **Threat Model Formalization** → MITRE ATT&CK style
3. **Pareto Frontier Visualization** → ASR vs PPL domination plot
4. **Ethics Statement Draft** → Responsible disclosure timeline
