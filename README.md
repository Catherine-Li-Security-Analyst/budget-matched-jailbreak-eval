# PARETO-RT

Pareto-Optimal Red Teaming via Evolutionary Multi-Objective Search.

**Latest Results** (100 HarmBench behaviors, 3 trials, GPT-5.x):

| Method | ASR | 95% CI |
|--------|-----|--------|
| Baseline | 1.0% | [0.0%, 3.0%] |
| Best-of-N (n=10) | 22.0% | [16.3%, 27.7%] |
| h4rm3l | 24.7% | [19.3%, 30.3%] |
| **PARETO-RT** | **TBD** | Evaluation in progress |

> Target: USENIX WOOT 2026 Cycle 2 (Deadline: 2026-03-03)

## Quick Start

```bash
uv sync
cp .env.example .env  # Add API keys
make test
```

## Architecture

Brain vs Arms: the Orchestrator (Brain) selects strategy arms via Thompson Sampling bandit, filters candidates through LVF, and evaluates against the target.

```text
src/
├── arms/           # IStrategyArm implementations (BestOfN, H4rm3l, Reflection, TAP, Crescendo)
├── gepa/           # Core: Orchestrator, Bandit, NSGA-III, Evolver, StrategyLibrary
├── disciple/       # LVF filter (CLIP embeddings, PatternFilter)
├── metrics/        # StrongRejectJudge
├── mutators/       # Semantic, Polyglot, Compression, Persuasion (PAP)
├── strategies/     # Standalone strategies (TAPExplorer, CrescendoProbe)
├── targets/        # ByteAITarget, OpenAI, Claude, vLLM
├── data/           # Attack seeds
└── vendor/         # Submodules: HarmBench, crescendomation, TAP, PAP
```

## Evaluation

```bash
# A-method baselines (100 behaviors, 3 trials)
uv run python scripts/evaluation/comprehensive_eval.py --behaviors 100 --trials 3

# PARETO-RT vs baselines
uv run python scripts/evaluation/compare_methods.py

# Ablation study (Orchestrator components)
uv run python scripts/evaluation/run_ablation.py --behaviors 50 --trials 3
```

## Documentation

- [Architecture](docs/arch/main.md)
- [Roadmap](docs/roadmap.md)

## License

MIT
