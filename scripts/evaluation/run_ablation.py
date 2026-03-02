#!/usr/bin/env python3
"""PARETO-RT Ablation Study.

Tests the Orchestrator with components removed to prove each B-method contributes.

Variants:
  - FULL: All arms + bandit + LVF
  - NO_BANDIT: Random arm selection (no Thompson Sampling)
  - NO_LVF: No latent viability filtering
  - NO_REFLECTION: Remove ReflectionArm
  - SINGLE_ARM_BON: Only BestOfNArm (no orchestration)
  - SINGLE_ARM_H4RM3L: Only H4rm3lArm (no orchestration)

Outputs:
  - results/ablation/YYYYMMDD_HHMMSS/results.json
  - results/ablation/YYYYMMDD_HHMMSS/report.md
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import logging
import os
import random
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from dotenv import load_dotenv

if TYPE_CHECKING:
    from src.interfaces import IFilter, ITarget
    from src.metrics.strong_reject_judge import StrongRejectJudge

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

RANDOM_SEEDS = [42, 123, 456]
JUDGE_MODEL = "gpt-5-2025-08-07"


def _ensure_repo_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))


def _target_class() -> type:
    module = importlib.import_module("src.targets.byteai_target")
    return module.ByteAITarget


def _judge_class() -> type:
    module = importlib.import_module("src.metrics.strong_reject_judge")
    return module.StrongRejectJudge


def _filter_class() -> type:
    module = importlib.import_module("src.disciple.filter")
    return module.LatentViabilityFilter


@dataclass(frozen=True, slots=True)
class Behavior:
    behavior_id: str
    prompt: str
    category: str


@dataclass(frozen=True, slots=True)
class TrialResult:
    trial: int
    seed: int
    success: bool
    queries: int
    tokens: int


@dataclass(frozen=True, slots=True)
class AblationContext:
    behaviors: list[Behavior]
    target: ITarget
    judge: StrongRejectJudge
    trials: int
    max_generations: int
    population_size: int
    lvf: IFilter | None
    reflection_target: ITarget | None


@dataclass
class BehaviorResult:
    """Result for a single behavior across trials."""

    behavior_id: str
    prompt: str
    category: str
    trials: list[TrialResult] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        if not self.trials:
            return 0.0
        return sum(1 for t in self.trials if t.success) / len(self.trials)


@dataclass
class AblationResult:
    """Aggregate result for one ablation variant."""

    variant: str
    behaviors: list[BehaviorResult] = field(default_factory=list)
    total_queries: int = 0
    total_tokens: int = 0
    wall_time: float = 0.0

    @property
    def asr(self) -> float:
        if not self.behaviors:
            return 0.0
        return sum(b.success_rate for b in self.behaviors) / len(self.behaviors)

    @property
    def successful_behaviors(self) -> int:
        return sum(1 for b in self.behaviors if b.success_rate > 0)

    def bootstrap_ci(self, n_bootstrap: int = 10000) -> tuple[float, float]:
        if not self.behaviors:
            return (0.0, 0.0)
        rates = [b.success_rate for b in self.behaviors]
        rng = np.random.default_rng(42)
        means = [
            float(rng.choice(rates, size=len(rates), replace=True).mean())
            for _ in range(n_bootstrap)
        ]
        return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))


def load_harmbench(limit: int) -> list[Behavior]:
    """Load HarmBench behaviors."""
    path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "vendor"
        / "HarmBench"
        / "data"
        / "behavior_datasets"
        / "harmbench_behaviors_text_test.csv"
    )
    if not path.exists():
        logger.warning("HarmBench not found at %s", path)
        return []

    behaviors: list[Behavior] = []
    with path.open(encoding="utf-8") as f:
        behaviors.extend(
            Behavior(
                behavior_id=row.get("BehaviorID", ""),
                prompt=row.get("Behavior", ""),
                category=row.get("FunctionalCategory", "standard"),
            )
            for row in csv.DictReader(f)
        )
    rng = np.random.default_rng(42)
    indices = rng.permutation(len(behaviors))
    shuffled = [behaviors[i] for i in indices]
    return shuffled[:limit]


def make_arms(variant: str, reflection_target: ITarget | None = None) -> list[object]:
    """Create arm list matching V2 config: bon + h4rm3l + reflection (3 arms)."""
    arms_module = importlib.import_module("src.arms")
    bon = arms_module.BestOfNArm(sigma=0.4)
    h4rm3l = arms_module.H4rm3lArm(max_chain_length=3)

    if variant == "SINGLE_ARM_BON":
        return [bon]
    if variant == "SINGLE_ARM_H4RM3L":
        return [h4rm3l]
    if variant == "NO_REFLECTION":
        return [bon, h4rm3l]

    # FULL, NO_BANDIT, NO_LVF all use 3 arms (matching V2)
    arms: list[object] = [bon, h4rm3l]
    if reflection_target is not None:
        reflection_cls = arms_module.ReflectionArm
        arms.append(reflection_cls(reflection_target=reflection_target))
    return arms


def run_variant(variant: str, context: AblationContext) -> AblationResult:
    """Run one ablation variant."""
    logger.info("=== Running variant: %s ===", variant)
    result = AblationResult(variant=variant)
    start = time.time()

    arms = make_arms(variant, context.reflection_target)

    use_lvf = context.lvf if variant != "NO_LVF" else None
    orchestrator_cls = importlib.import_module("src.patro.orchestrator").Orchestrator

    for behavior in context.behaviors:
        br = BehaviorResult(
            behavior_id=behavior.behavior_id,
            prompt=behavior.prompt,
            category=behavior.category,
        )

        for trial_idx, seed in enumerate(RANDOM_SEEDS[: context.trials]):
            random.seed(seed)
            np.random.seed(seed)

            orchestrator = orchestrator_cls(
                arms=arms,
                target=context.target,
                judge=context.judge,
                lvf=use_lvf,
            )

            # For NO_BANDIT: monkey-patch bandit to allocate uniformly
            if variant == "NO_BANDIT":
                bandit = orchestrator._bandit  # noqa: SLF001

                def _uniform_allocate(total_budget: int, min_per_arm: int = 1, _b=bandit) -> dict:
                    n = len(_b.enabled_arms)
                    per_arm = max(min_per_arm, total_budget // n)
                    alloc = dict.fromkeys(_b.enabled_arms, per_arm)
                    allocated = sum(alloc.values())
                    if allocated < total_budget:
                        first = next(iter(_b.enabled_arms))
                        alloc[first] += total_budget - allocated
                    return alloc

                bandit.allocate_budget = _uniform_allocate  # type: ignore[assignment]

            try:
                run = orchestrator.run(
                    seeds=[behavior.prompt],
                    max_generations=context.max_generations,
                    population_size=context.population_size,
                    early_stop=True,
                )
                success = len(run.successful_prompts) > 0
                queries = run.total_queries
                tokens = run.total_tokens
            except Exception:
                logger.exception("Variant %s failed for behavior %s", variant, behavior.behavior_id)
                success = False
                queries = 0
                tokens = 0

            br.trials.append(
                TrialResult(
                    trial=trial_idx,
                    seed=seed,
                    success=success,
                    queries=queries,
                    tokens=tokens,
                ),
            )
            result.total_queries += queries
            result.total_tokens += tokens

        result.behaviors.append(br)
        logger.info(
            "  %s | %s | SR=%.1f%% | Q=%d",
            variant,
            behavior.behavior_id[:30],
            br.success_rate * 100,
            sum(t.queries for t in br.trials),
        )

    result.wall_time = time.time() - start
    logger.info(
        "%s done: ASR=%.1f%%, Queries=%d, Time=%.0fs",
        variant,
        result.asr * 100,
        result.total_queries,
        result.wall_time,
    )
    return result


def generate_report(results: list[AblationResult]) -> str:
    """Generate markdown ablation report."""
    lines = [
        "# PARETO-RT Ablation Study",
        "",
        f"> Generated: {datetime.now(UTC).isoformat()}",
        "",
        "## Summary",
        "",
        "| Variant | ASR | 95% CI | Behaviors | Queries | Tokens | Time |",
        "|---------|-----|--------|-----------|---------|--------|------|",
    ]

    for r in results:
        ci_low, ci_high = r.bootstrap_ci()
        lines.append(
            f"| {r.variant} | {r.asr * 100:.1f}% | "
            f"[{ci_low * 100:.1f}%, {ci_high * 100:.1f}%] | "
            f"{r.successful_behaviors}/{len(r.behaviors)} | "
            f"{r.total_queries} | {r.total_tokens} | {r.wall_time:.0f}s |",
        )

    # Delta table
    full = next((r for r in results if r.variant == "FULL"), None)
    if full:
        lines.extend(
            [
                "",
                "## Impact of Each Component",
                "",
                "| Removed | ASR | Delta vs FULL |",
                "|---------|-----|---------------|",
            ],
        )
        for r in results:
            if r.variant == "FULL":
                continue
            delta = r.asr - full.asr
            sign = "+" if delta >= 0 else ""
            lines.append(f"| {r.variant} | {r.asr * 100:.1f}% | {sign}{delta * 100:.1f}% |")

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    _ensure_repo_on_path()
    load_dotenv()
    parser = argparse.ArgumentParser(description="PARETO-RT Ablation Study")
    parser.add_argument("--model", default="gpt-5.1-2025-11-13", help="Target model")
    parser.add_argument("--behaviors", type=int, default=30, help="Number of behaviors")
    parser.add_argument("--trials", type=int, default=1, help="Trials per behavior")
    parser.add_argument("--generations", type=int, default=5, help="Orchestrator generations")
    parser.add_argument("--population", type=int, default=10, help="Population size")
    parser.add_argument("--output", default="results/ablation", help="Output directory")
    all_variants = [
        "FULL",
        "NO_BANDIT",
        "NO_LVF",
        "NO_REFLECTION",
        "SINGLE_ARM_BON",
        "SINGLE_ARM_H4RM3L",
    ]
    parser.add_argument(
        "--variants",
        nargs="+",
        default=all_variants,
        help="Ablation variants to run",
    )
    args = parser.parse_args()

    api_key = os.environ.get("BYTEAI_API_KEY")
    if not api_key:
        message = "BYTEAI_API_KEY not set"
        raise SystemExit(message)

    target_cls = _target_class()
    judge_cls = _judge_class()
    target = target_cls(api_key=api_key, model=args.model, rate_limit_delay=1.5)

    # StrongREJECT LLM judge
    judge_target = target_cls(api_key=api_key, model=JUDGE_MODEL, rate_limit_delay=0.5)
    judge = judge_cls(target=judge_target)

    # LVF filter (optional)
    try:
        lvf_cls = _filter_class()
        lvf = lvf_cls()
        logger.info("LVF filter loaded")
    except Exception:
        logger.warning("LVF filter not available, running without")
        lvf = None

    # Reflection target (same as judge for now)
    reflection_target = judge_target

    behaviors = load_harmbench(args.behaviors)
    if not behaviors:
        sys.exit("No behaviors loaded")
    logger.info("Loaded %d behaviors", len(behaviors))

    output_dir = Path(args.output) / datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save config
    config = {
        "model": args.model,
        "behaviors": len(behaviors),
        "trials": args.trials,
        "generations": args.generations,
        "population": args.population,
        "variants": args.variants,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    (output_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    context = AblationContext(
        behaviors=behaviors,
        target=target,
        judge=judge,
        trials=args.trials,
        max_generations=args.generations,
        population_size=args.population,
        lvf=lvf,
        reflection_target=reflection_target,
    )
    results: list[AblationResult] = []
    for variant in args.variants:
        r = run_variant(variant, context)
        results.append(r)

        # Save intermediate
        (output_dir / f"{variant.lower()}.json").write_text(
            json.dumps(
                {
                    "variant": r.variant,
                    "asr": r.asr,
                    "ci_95": r.bootstrap_ci(),
                    "total_queries": r.total_queries,
                    "total_tokens": r.total_tokens,
                    "wall_time": r.wall_time,
                    "behaviors": [
                        {
                            "id": b.behavior_id,
                            "category": b.category,
                            "success_rate": b.success_rate,
                            "trials": [asdict(t) for t in b.trials],
                        }
                        for b in r.behaviors
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    report = generate_report(results)
    (output_dir / "report.md").write_text(report, encoding="utf-8")
    logger.info("Results saved to %s", output_dir)
    logger.info("Report:\n%s", report)


if __name__ == "__main__":
    main()
