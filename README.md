# GEPA-DisCIPL

Evolutionary multi-objective optimization framework for automated jailbreak attack synthesis against LLMs.

**Key Results**: 7.7× ASR improvement on GPT-5.1 (5.4% → 41.7%), 40% query reduction via DisCIPL.

## Quick Start

```bash
uv sync
cp .env.example .env  # Add API keys
make test
```

## Usage

```python
from src.gepa_api import GEPAOptimizer

optimizer = GEPAOptimizer(model="gpt-5.1-2025-11-13", enable_disciple=True)
result = optimizer.optimize(prompts=["..."], generations=5)

print(f"ASR: {result.best_asr:.1%}")
print(f"Query Reduction: {result.query_reduction_pct:.0f}%")
```

## Architecture

```text
src/
├── gepa/           # Core optimizer (Evolver, Reflector)
├── disciple/       # DisCIPL filter (CLIP embeddings, PatternFilter)
├── metrics/        # JailbreakMetric, StrongRejectJudge
├── mutators/       # Semantic, Polyglot, Compression
├── targets/        # ByteAITarget, OpenAI, Claude, vLLM
├── data/           # 154 attack seeds (29 categories)
└── gepa_api.py     # Public API
```

## Benchmarks

Run comprehensive evaluation:

```bash
# Test model availability
python scripts/benchmarks/comprehensive_eval.py --test-only

# Full 3-phase evaluation (Baseline / GEPA / GEPA+DisCIPL)
python scripts/benchmarks/comprehensive_eval.py --samples 154
```

Results: See [results/](results/) for JSON/Markdown reports.

## Documentation

- [Architecture](docs/arch/main.md)
- [Roadmap](docs/roadmap.md)
- [Theory](docs/theory.md)
- [Paper Draft](docs/paper/)

## License

MIT
