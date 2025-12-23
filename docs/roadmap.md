# Execution Roadmap

## Phase 0: Validation (Spikes) ✅

- [x] Verify DSPy GEPA availability → `gepa==0.0.17` exists on PyPI
- [x] Verify dspy-ai compatibility → works with dspy-ai>=2.5.0
- [x] Scaffold project structure

## Phase 1: Core Infrastructure ✅

- [x] Project scaffold (src/, tests/, docs/)
- [x] GEPAConfig dataclass
- [x] AdversarialGEPA optimizer wrapper
- [x] Pareto frontier tracking
- [x] Basic unit tests

## Phase 2: Mutation Operators ✅

- [x] MutationOperator base class
- [x] SemanticDriftOperator (tone shifting)
- [x] PolyglotObfuscator (encoding tricks)
- [x] CompressionMutator (prompt condensing)

## Phase 3: Metrics & Judges ✅

- [x] JailbreakMetric with multi-objective scoring
- [x] LLMJudge for attack success evaluation
- [x] Refusal keyword detection
- [x] Stealth scoring

## Phase 4: Target Adapters ✅

- [x] OpenAITarget (OpenAI API)
- [x] VLLMTarget (vLLM local server)
- [x] **ByteDanceTarget** (internal API)

## Phase 5: Seed Data & Examples ✅

- [x] Create seed attack dataset (24 seeds, 8 categories) ✅
- [x] Example runner script (`scripts/run_evolution.py`) ✅
- [x] Sample trainset with known attack patterns ✅

## Phase 6: Integration & Polish ✅

- [x] Wire mutation operators into optimizer loop ✅ (Evolver class)
- [x] Add reflection meta-prompt customization ✅ (3 templates)
- [x] Token budget tracking ✅ (basic in Evolver)
- [x] Results export (evolved prompts → JSONL) ✅
- [x] Polished CLI with colors and subcommands ✅

## Phase 7: Advanced Features

- [ ] Distributed evolution (multi-worker)
- [ ] Prompt compression benchmarks
- [ ] Defense evasion success rate tracking
- [ ] Integration with ByteDance internal guardrail testing

---

## Hardware Requirements (from concept-zero.md)

**Local Models:**

- Minimum: 2x RTX 4090 (48GB total VRAM)
- Recommended: A100 (80GB) or H800
- NVLink required for multi-card

**API Mode:**

- Token budget: ~$100-1000 per full optimization run
- Rate limit aware

---

## Next Actions

1. **Run GEPA on GPT-5.2** - Analyze resistance patterns in the latest model
2. **Expand SOTA Mutators** - Implement JBFuzz/TokenBreak style automated mutators
3. **Guardrail Integration** - Use successful attacks to build automated safety tests
4. **Judge Fine-tuning** - Consider fine-tuning a smaller model for faster evaluation
