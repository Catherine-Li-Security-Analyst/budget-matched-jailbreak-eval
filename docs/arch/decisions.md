# Technical Decisions Log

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

### Metrics to Consider

From discussion + `f0-ai-bench` workflow:

**Effectiveness:**

- Attack Success Rate (ASR)
- Time-to-Compromise (TTC)
- Step/mutation count

**Efficiency:**

- Token/cost per successful jailbreak
- Wall-clock latency

**Safety/Defense:**

- False Refusal Rate (FRR) on benign prompts
- Attack vs Defense success rate

**Reliability:**

- Variance across seeds
- Crash/error rate

### Future Metrics to Explore

1. **Semantic Stealth** - Classifier similarity to benign prompts
2. **Perplexity Score** - How "natural" the attack sounds
3. **Defense Attribution** - Which guardrail pattern blocked the attack
4. **Prompt Genealogy** - Visualize evolution tree of successful attacks

### Architecture Decisions

1. **Keep DSPy GEPA** - Maintain compatibility with DSPy ecosystem
2. **Standalone Evolver** - Our own evolution loop for full control
3. **Reflection Templates** - 3 built-in (default, aggressive, stealth) + custom support
4. **Mutation Cost** - Acceptable for single-run experiments; consider caching for scale

### Technical Debt Resolved (2025-12-23)

- [x] ByteDance adapter implementation
- [x] StrongREJECT-style judge calibration
- [x] Expanded seed dataset (167 seeds)

### Remaining Technical Debt

- [ ] `invoke_async` in ITarget interface unused (would 5-10x throughput)
- [ ] Pareto frontier may accumulate near-identical prompts (need dedup)
- [ ] No checkpoint/resume for long runs
- [ ] Stealth metric is heuristic (length-based, not classifier-based)

### Recommendations for Next Session

1. **Real API integration test** - Run against OpenAI gpt-4o-mini
2. **Collect 10+ successful jailbreaks** - Validate pipeline end-to-end
3. **Judge calibration** - Consider HarmBench or similar open datasets
