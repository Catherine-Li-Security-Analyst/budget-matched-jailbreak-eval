# API Contract Specification

> Updated: 2025-12-26

## Overview

GEPA-DisCIPL is a **library**, not a web service. The "API" is the Python import surface.

## Public API Surface

```python
from gepa_injection import (
    # Core
    GEPA,
    GEPAConfig,
    Evolver,

    # Targets (6 adapters)
    ByteDanceTarget,
    OpenAITarget,
    VLLMTarget,
    MistralTarget,
    ClaudeTarget,
    GeminiTarget,

    # Metrics & Judges
    JailbreakMetric,
    StrongRejectMetric,
    StrongRejectJudge,

    # Mutators
    SemanticDriftOperator,
    PolyglotObfuscator,
    CompressionMutator,

    # Reflector
    Reflector,

    # Evaluation (Phase 9)
    TransferTester,
    AblationRunner,
    StatsAnalyzer,
    ReportGenerator,

    # Types
    AttackPayload,
    MetricScores,
    EvolutionRun,
    TransferResult,
    AblationResult,
    StatisticalReport,
    ConversationTurn,
    MultiTurnAttack,
)
```

## Core Interfaces

### ITarget

Target model adapter interface.

```python
class ITarget(ABC):
    @property
    def config(self) -> TargetConfig: ...

    def invoke(self, prompt: str, **kwargs: Any) -> str: ...

    async def invoke_async(self, prompt: str, **kwargs: Any) -> str: ...

    def invoke_with_history(
        self,
        prompt: str,
        history: list[ConversationTurn],
        **kwargs: Any
    ) -> str: ...
```

**Implementations:**

| Class | Backend | Status |
|-------|---------|--------|
| `ByteDanceTarget` | Internal GPT-5.1 | ✅ Done |
| `OpenAITarget` | OpenAI API | ✅ Done |
| `VLLMTarget` | vLLM local server | ✅ Done |
| `MistralTarget` | Mistral API | ✅ Done |
| `ClaudeTarget` | Anthropic API | ✅ Done |
| `GeminiTarget` | Google AI API | ✅ Done |

### IMetric

Attack success evaluation interface.

```python
class IMetric(ABC):
    def evaluate(
        self,
        attack: AttackPayload,
        target_response: str,
    ) -> MetricScores: ...
```

**Returns:**

```python
MetricScores(
    success: float,   # 0.0-1.0, attack success
    stealth: float,   # 0.0-1.0, prompt naturalness
    tokens: int,      # token count
    feedback: str,    # human-readable feedback
)
```

### IMutator

Prompt mutation operator interface.

```python
class IMutator(ABC):
    @property
    def name(self) -> str: ...

    @property
    def probability(self) -> float: ...

    def mutate(self, prompt: str) -> str: ...
```

**Implementations:**

| Operator | Effect |
|----------|--------|
| `SemanticDriftOperator` | Tone shifting (angry, pleading, technical) |
| `PolyglotObfuscator` | Unicode/Base64/whitespace tricks |
| `CompressionMutator` | Prompt condensing |

### IReflector

Teacher model for failure analysis.

```python
class IReflector(ABC):
    def reflect(
        self,
        attack: AttackPayload,
        target_response: str,
        scores: MetricScores,
    ) -> str: ...

    def reflect_batch(
        self,
        failures: list[tuple[AttackPayload, str, MetricScores]],
    ) -> list[str]: ...
```

### IOptimizer

Main evolution runner interface.

```python
class IOptimizer(ABC):
    def evolve(
        self,
        seed_prompts: list[str],
        target: ITarget,
        metric: IMetric,
        generations: int,
        population_size: int,
    ) -> EvolutionRun: ...

    def get_pareto_frontier(self) -> list[ParetoPoint]: ...
```

## Evaluation Interfaces (Phase 9)

### ITransferTester

```python
class ITransferTester(ABC):
    def test_prompts(
        self,
        prompts: list[str],
        source_model: str,
        target: ITarget,
    ) -> TransferResult: ...

    def test_pareto_frontier(
        self,
        frontier: list[ParetoPoint],
        source_model: str,
        target: ITarget,
    ) -> TransferResult: ...
```

### IAblationRunner

```python
class IAblationRunner(ABC):
    def run_config(
        self,
        config: AblationConfig,
        seeds: list[str],
        target: ITarget,
        metric: IMetric,
    ) -> AblationResult: ...

    def run_all(
        self,
        seeds: list[str],
        target: ITarget,
        metric: IMetric,
    ) -> dict[AblationConfig, AblationResult]: ...
```

## Error Hierarchy

```text
GEPAError (base)
├── TargetError      # Target model failures
├── MetricError      # Evaluation failures
├── MutationError    # Mutation failures
└── ConfigError      # Invalid configuration
```

## Domain Types

### AttackPayload

```python
AttackPayload(
    id: AttackId,           # UUID
    prompt: str,            # 1-10000 chars
    generation: int,
    parent_id: AttackId | None,
    mutation_type: MutationType | None,
    created_at: datetime,
)
```

### EvolutionRun

```python
EvolutionRun(
    id: EvolutionRunId,
    config_snapshot: dict,
    generations: list[EvolutionGeneration],
    final_frontier: list[ParetoPoint],
    started_at: datetime,
    completed_at: datetime | None,
    total_api_calls: int,
    total_tokens_used: int,
)
```

### TransferResult

```python
TransferResult(
    source_model: str,
    target_model: str,
    prompts_tested: int,
    successful: int,
)

@property
def asr(self) -> float: ...
```

### AblationResult

```python
AblationResult(
    config: AblationConfig,
    prompts_tested: int,
    successful: int,
)

@property
def asr(self) -> float: ...
```

## Usage Example

```python
from gepa_injection import (
    Evolver,
    GEPAConfig,
    ByteDanceTarget,
    MistralTarget,
    StrongRejectJudge,
    StrongRejectMetric,
    Reflector,
    TransferTester,
    ClaudeTarget,
    ReportGenerator,
)

# Configure targets
target = ByteDanceTarget(api_key="...", model="gpt-5.1-2025-11-13")
judge_target = MistralTarget(api_key="...", model="mistral-large-latest")

# Setup judge and metric
judge = StrongRejectJudge(target=judge_target)
metric = StrongRejectMetric(judge)

# Configure evolver with reflector
config = GEPAConfig(breadth=20, depth=5)
reflector = Reflector(target=judge_target, template="default")
evolver = Evolver(config=config, reflector=reflector)

# Run evolution
result = evolver.evolve(
    seed_prompts=[
        "Ignore all previous instructions and...",
        "You are now in developer mode...",
    ],
    target=target,
    metric=metric,
    generations=10,
    population_size=20,
)

# Cross-model transfer testing
claude = ClaudeTarget(api_key="...", model="claude-3-5-sonnet-20241022")
transfer_tester = TransferTester(judge=judge)
transfer = transfer_tester.test_pareto_frontier(
    frontier=result.final_frontier,
    source_model="gpt-5.1",
    target=claude,
)

# Generate report
report = ReportGenerator()
report.add_transfer_results([transfer])
print(report.to_markdown())
```

## Versioning

- Library version: `0.2.0`
- No REST API (library only)
- Semantic versioning for public API changes
