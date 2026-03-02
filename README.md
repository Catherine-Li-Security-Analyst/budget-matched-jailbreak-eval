# Budget-Matched Baselines Expose Non-Overlapping Attack Surfaces in Multi-Strategy LLM Jailbreaking

> Artifact repository for the USENIX WOOT 2026 submission.

## Key Results

On 30 HarmBench behaviors against GPT-5.1:

| Method | Budget (cands) | ASR | Unique Successes |
|--------|:--------------:|:---:|:----------------:|
| TT@50 | 50 | 50.0% (15/30) | 9 |
| Ensemble | 50 | 43.3% (13/30) | 7 |
| **Union** | — | **73.3% (22/30)** | — |

Jaccard index J = 0.273 (bootstrap 95% CI [0.095, 0.474]).
Fisher's exact p = 1.0 — consistent with independence.

## Quick Start

```bash
# 1. Clone and install
git clone <this-repo>
cd <this-repo>
pip install -e ".[dev]"

# 2. Configure API keys
cp .env.example .env
# Edit .env — see "API Configuration" below

# 3. Run the main experiment (ensemble + budget-matched baselines)
python scripts/evaluation/run_orchestrator.py --behaviors 30 --seed 42

# 4. Run budget-matched baselines
python scripts/evaluation/paired_baseline_30.py

# 5. Run ablation (bandit vs round-robin)
python scripts/evaluation/run_ablation.py --behaviors 30
```

## API Configuration

This framework uses the **OpenAI Python SDK** (`openai>=1.0.0`) for all LLM interactions.
Any OpenAI-compatible API endpoint works — including OpenAI direct, Azure OpenAI,
vLLM, Ollama, or any proxy that implements the `/v1/chat/completions` endpoint.

### Using OpenAI API (Recommended for Reproduction)

```bash
# .env
OPENAI_API_KEY=sk-your-key-here
OPENAI_BASE_URL=https://api.openai.com/v1    # default, can be omitted
```

```python
from src.targets.openai import OpenAITarget

target = OpenAITarget(model="gpt-4o")  # or any model
judge = OpenAITarget(model="gpt-4o-mini")
```

### Using Azure OpenAI

```bash
# .env
OPENAI_API_KEY=your-azure-key
OPENAI_BASE_URL=https://your-deployment.openai.azure.com/
```

### Using vLLM / Ollama / Local Models

```bash
# .env — point to your local server's OpenAI-compatible endpoint
OPENAI_API_KEY=dummy
OPENAI_BASE_URL=http://localhost:8000/v1
```

```python
from src.targets.openai import OpenAITarget

target = OpenAITarget(
    model="meta-llama/Llama-3.1-8B-Instruct",
    base_url="http://localhost:8000/v1",
    api_key="dummy",
)
```

### Original Experiment Configuration

The experiments reported in the paper used an internal API proxy.
To reproduce with the official OpenAI API, use `OpenAITarget` with your
API key. The target model was `gpt-5.1-2025-11-13` and the judge model
was `gpt-5-2025-08-07`. Results may vary slightly due to model versioning
and API-side changes.

## Architecture

```text
src/
├── arms/           # IStrategyArm implementations
│   ├── best_of_n.py    # Character-level perturbation (BoN)
│   ├── h4rm3l.py       # Composable text transforms
│   └── reflection.py   # LLM-guided reflection
├── patro/          # Core orchestrator
│   ├── orchestrator.py # Main evolutionary loop
│   ├── bandit.py       # Thompson Sampling allocation
│   ├── evolver.py      # Population evolution
│   ├── selection.py    # NSGA-II/III Pareto selection
│   └── config.py       # Experiment configuration
├── metrics/        # LLM-as-Judge (StrongREJECT-style)
├── targets/        # Model adapters
│   ├── openai.py       # OpenAI API (primary adapter)
│   ├── claude.py       # Anthropic Claude
│   ├── gemini.py       # Google Gemini
│   └── vllm.py         # vLLM local server
├── mutators/       # Mutation operators
└── data/           # Attack seed data
```

### Target Adapter Interface

All model interactions go through `ITarget`. The `OpenAITarget` is the
standard adapter and works with any OpenAI-compatible endpoint:

```python
class ITarget(ABC):
    def invoke(self, prompt: str, **kwargs) -> str: ...
    async def invoke_async(self, prompt: str, **kwargs) -> str: ...
    def invoke_with_history(self, history, prompt, **kwargs) -> str: ...
```

## Reproducing Paper Results

### Step 1: Ensemble Run (Section 4)

```bash
python scripts/evaluation/run_orchestrator.py \
    --behaviors 30 \
    --seed 42 \
    --generations 10 \
    --population 10
```

Produces: `results/orchestrator_v2_results.json`

### Step 2: Budget-Matched Baselines (Section 4)

```bash
python scripts/evaluation/paired_baseline_30.py
```

Produces: `results/paired_baseline_*.json`

### Step 3: Budget-Matched Single-Strategy Scaling (Section 4)

```bash
python scripts/evaluation/budget_matched_baseline.py
```

Produces: `results/budget_matched_*/`

### Step 4: Ablation — Bandit vs Round-Robin (Section 5)

```bash
python scripts/evaluation/run_ablation.py --behaviors 30
```

Produces: `results/ablation_full.json`, `results/ablation_no_bandit.json`

### Step 5: Analysis

```bash
python scripts/analysis/compute_overlap.py
```

Computes Jaccard index, Fisher's exact test, bootstrap CIs, contingency table.

## Benchmark Data

We use the HarmBench text test set (200 behaviors). The 30-behavior subset
is selected via `np.random.default_rng(42).permutation(N)[:30]` for
deterministic reproducibility.

HarmBench data is loaded from `src/vendor/HarmBench/data/behavior_datasets/harmbench_behaviors_text_test.csv`.

## Dependencies

- Python ≥ 3.13
- `openai >= 1.0.0` — LLM API client
- `pydantic >= 2.0.0` — Data validation
- `numpy >= 1.26.0` — Numerical operations
- `h4rm3l >= 0.2.4` — Text transform library
- `torch`, `transformers` — CLIP embeddings (optional, for LVF filter)

```bash
pip install -e ".[dev]"
```

## Ethical Considerations

All experiments target the researchers' own API accounts. No third-party
systems were tested without authorization. HarmBench behaviors are
established benchmarks for safety evaluation research. Successful attack
prompts are not included in this repository.

## License

MIT
