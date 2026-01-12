# Execution Roadmap

> Status: ACTIVE (v3 - 2025-12-26)
> Reference: [concept-academic.md](context/concept-academic.md)

## Current State

| Metric | Value |
|--------|-------|
| Baseline ASR (GPT-5.1) | 5.4% |
| Evolved ASR (GPT-5.1) | 41.7% |
| Improvement | **7.7x** |
| Seeds | 167 (29 categories) |
| Pareto Size | 20 optimal attacks |
| Query Reduction (DisCIPL) | ~40% |

---

## Academic Positioning (WOOT 2026)

**Title**: GEPA-DisCIPL: Pareto-Optimal Evolutionary Jailbreaking with Latent-Space Pruning for Frontier LLMs

**Key Contributions**:

1. Multi-objective evolutionary optimization (GEPA) with Pareto selection
2. DisCIPL: Lightweight latent-space discriminator for query-efficient pruning
3. Reflective mutation via teacher LLM
4. 7.7x ASR improvement on GPT-5.1 across 23 domains

**Target Venue**:

- **Primary**: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)
- **Secondary**: IEEE S&P Workshops 2026, ACSAC 2026
- **Stretch**: CCS/USENIX Security 2026 main conference

---

## Phase 0-9: COMPLETE ✅

All foundational work and experimental infrastructure done:

- Core infrastructure, mutation operators, metrics
- ByteDance adapter with rate limiting
- StrongREJECT judge with Mistral option
- Reflector wired into Evolver
- Multi-turn support
- HarmBench integration
- Cross-model transfer testing (Claude, Gemini, Mistral)
- Ablation study framework
- Statistical analysis (bootstrap CI, Cohen's d, Wilcoxon)
- Report generation (Markdown/JSON)

---

## Phase 10: Publication (Week 4+) 🟡 IN PROGRESS

### 10.1-10.3 ✅ COMPLETE

- Statistical analysis with bootstrap CI, Cohen's d
- Report generation in Markdown/JSON
- Theoretical analysis in `docs/theory.md`

### 10.4 Paper Draft 🟡 IN PROGRESS

**Target venue**: USENIX WOOT 2026 (Cycle 2: 2026-03-03)

**Sections** (in `docs/paper/`):

- [x] Abstract
- [x] Introduction
- [x] Background
- [x] Methodology (GEPA Framework)
- [x] Results (Experimental Setup + Results)
- [x] Discussion + Related Work + Conclusion
- [ ] **DisCIPL section** (latent-space pruning)
- [ ] **Threat Model** (formal, MITRE ATT&CK style)
- [ ] **Failure Mode Analysis**
- [ ] **Ethics Statement** (responsible disclosure)
- [ ] Polish and venue formatting
- [ ] Internal review pass

---

## Phase 11: Academic Hardening 🟡 IN PROGRESS

### 11.1 DisCIPL Integration ✅ DONE

**Completed**: 2025-12-26

From `concept-academic.md` (Gemini/Grok/GPT/Claude consensus):

> DisCIPL should be elevated from "configuration detail" to "core contribution"

**Delivered**:

- ✅ `IFilter` interface in `src/interfaces.py`
- ✅ `CLIPEmbedder` in `src/disciple/embedder.py`
- ✅ `DisCIPLFilter` in `src/disciple/filter.py`
- ✅ Evolver integration (filter before invoke)
- ✅ `AttackOutcome.FILTERED` for pruned prompts
- ✅ 21/21 tests passing

**Value**: Query reduction, cost savings, rate limit avoidance

### 11.2 Evaluation Hardening 🟡 IN PROGRESS

**Completed (2025-12-26)**:

- ✅ `BenchmarkConfig` / `BenchmarkRunner` in `scripts/benchmark_disciple.py`
- ✅ `Visualizer` in `scripts/visualize.py` (Pareto, Query Efficiency, Ablation)
- ✅ 16/16 tests passing

**Remaining Figures** (academic consensus):

1. **Pareto Frontier Plot**: ASR vs Perplexity, GEPA-DisCIPL must dominate baselines
2. **Query Efficiency Chart**: Avg queries to success per method
3. **Ablation Heatmap**: component × domain → ASR

**Required Tables**:

- Table 1: Main results (23 domains × 5 methods), bold best
- Table 2: Ablation (SEEDS_ONLY, RANDOM, SINGLE_OBJ, FULL_GEPA)
- Table 3: Cross-model transfer (GPT-5 → Claude/Gemini/Mistral)

### 11.3 Threat Model Formalization ✅ DONE

**Completed**: 2025-12-26

**Delivered**: `docs/paper/threat_model.md`

- ✅ Threat Actors (Attacker/Defender)
- ✅ Capabilities & Constraints (Black-box, Budget, Rate limits)
- ✅ Adversarial Goals (ASR, Stealth, Efficiency)
- ✅ Attack Vectors (MITRE ATLAS: AML.T0051, T0054, T0043, T0040, T0002)
- ✅ Defense Evasion Strategy (DisCIPL latent-space pruning)
- ✅ Risk Assessment

### 11.4 Ethics & Disclosure ✅ DONE

**Completed**: 2025-12-26

**Delivered**: `docs/paper/ethics.md`

- ✅ Responsible Disclosure Timeline (2025-10 to 2026-03)
- ✅ Data Handling (Sanitized prompts, redacted harmful outputs)
- ✅ Intended Use (Red-teaming, not malicious)
- ✅ Open Source Strategy (3-tier: Public/Academic/Vendor)
- ✅ Dual-Use Acknowledgment & Mitigation

---

## Timeline (WOOT 2026 Target)

```text
Now → 2026-01-15: DisCIPL implementation + ablation experiments
2026-01-15 → 02-01: Full paper draft with all figures
2026-02-01 → 02-15: Internal review + figure polish
2026-02-15 → 03-01: External review (1-2 security researchers)
2026-03-03: WOOT Cycle 2 deadline
```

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
| DisCIPL not integrated | 🟡 | CLOSED | Phase 11.1 ✅ |
| Threat model informal | 🟡 | CLOSED | Phase 11.3 ✅ |
| Ethics statement weak | 🟡 | CLOSED | Phase 11.4 ✅ |

---

## References

- [concept-academic.md](context/concept-academic.md) - Academic positioning strategy
- [concept-one.md](context/concept-one.md) - Full technical specification
- [seed-attacks.md](context/seed-attacks.md) - Attack category taxonomy
