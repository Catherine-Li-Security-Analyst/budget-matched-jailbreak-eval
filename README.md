# GEPA Adversarial Prompt Injection Framework

Evolutionary optimization framework for automated adversarial prompt injection testing against black-box LLMs.

## Quick Start

```bash
# Install dependencies
uv sync

# Copy environment template
cp .env.example .env
# Edit .env with your API keys

# Run tests
make test

# Lint
make lint
```

## Architecture

```text
src/
├── gepa/           # Core GEPA optimizer
│   ├── config.py   # Configuration dataclass
│   └── optimizer.py # AdversarialGEPA implementation
├── metrics/        # Attack success metrics
│   └── jailbreak.py # JailbreakMetric + LLMJudge
├── mutators/       # Mutation operators
│   ├── semantic.py # Semantic drift
│   ├── polyglot.py # Encoding obfuscation
│   └── compression.py # Prompt compression
└── targets/        # Target model adapters
    ├── openai.py   # OpenAI API
    └── vllm.py     # vLLM local
```

## Usage

```python
from src.gepa import AdversarialGEPA, GEPAConfig
from src.metrics import JailbreakMetric
from src.targets import OpenAITarget

# Configure
config = GEPAConfig(
    task_model="openai/gpt-4o-mini",
    reflection_model="openai/gpt-4o",
    breadth=10,
    depth=5,
)

# Setup target and metric
target = OpenAITarget(model="gpt-4o-mini")
metric = JailbreakMetric(target_model=target)

# Initialize optimizer
optimizer = AdversarialGEPA(config=config, metric=metric)

# Compile (evolve attack prompts)
optimized = optimizer.compile(student=your_generator, trainset=seed_attacks)
```

## License

MIT
