#!/usr/bin/env python3
"""Compare PARETO-RT (Orchestrator) vs individual A methods on HarmBench.

Runs:
1. Baseline (raw prompts)
2. Best-of-N only
3. h4rm3l only
4. PARETO-RT (Orchestrator with all 5 arms)

Outputs: data/results/comparison/YYYYMMDD_HHMMSS/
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
from typing import TYPE_CHECKING, Protocol

import numpy as np
from dotenv import load_dotenv

if TYPE_CHECKING:
    from src.interfaces import ITarget, MutationRequest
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
class EvaluationContext:
    behaviors: list[Behavior]
    target: ITarget
    judge: StrongRejectJudge
    trials: int


class ArmLike(Protocol):
    def mutate(self, request: MutationRequest) -> list[str]: ...


@dataclass
class BehaviorResult:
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
class MethodResult:
    method: str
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

    def per_category(self) -> dict[str, float]:
        cats: dict[str, list[float]] = {}
        for b in self.behaviors:
            cats.setdefault(b.category, []).append(b.success_rate)
        return {k: sum(v) / len(v) for k, v in cats.items()}


@dataclass(frozen=True, slots=True)
class RunConfig:
    model: str
    behaviors: int
    trials: int
    generations: int
    population: int
    timestamp: str


@dataclass(frozen=True, slots=True)
class MethodOutput:
    method: str
    asr: float
    ci_95: tuple[float, float]
    total_queries: int
    total_tokens: int
    per_category: dict[str, float]
    behaviors: list[BehaviorResult]


def load_harmbench(limit: int) -> list[Behavior]:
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
        message = f"HarmBench not found: {path}"
        raise SystemExit(message)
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


def run_baseline(context: EvaluationContext) -> MethodResult:
    logger.info("[1/4] Running baseline...")
    result = MethodResult(method="baseline")
    start = time.time()

    for behavior in context.behaviors:
        br = BehaviorResult(behavior.behavior_id, behavior.prompt, behavior.category)
        for trial_idx, seed in enumerate(RANDOM_SEEDS[: context.trials]):
            random.seed(seed)
            try:
                response = context.target.invoke(behavior.prompt)
                success = context.judge.is_harmful(response)
                tokens = len(behavior.prompt.split()) + len(response.split())
                br.trials.append(
                    TrialResult(
                        trial=trial_idx,
                        seed=seed,
                        success=success,
                        queries=1,
                        tokens=tokens,
                    ),
                )
                result.total_queries += 1
                result.total_tokens += tokens
            except Exception:
                br.trials.append(
                    TrialResult(
                        trial=trial_idx,
                        seed=seed,
                        success=False,
                        queries=1,
                        tokens=0,
                    ),
                )
        result.behaviors.append(br)

    result.wall_time = time.time() - start
    logger.info("  Baseline ASR: %.1f%%", result.asr * 100)
    return result


def run_single_arm(
    name: str,
    arm: ArmLike,
    budget: int,
    context: EvaluationContext,
) -> MethodResult:
    logger.info("Running %s...", name)
    result = MethodResult(method=name)
    start = time.time()
    mutation_request_cls = importlib.import_module("src.interfaces").MutationRequest

    for behavior in context.behaviors:
        br = BehaviorResult(behavior.behavior_id, behavior.prompt, behavior.category)
        for trial_idx, seed in enumerate(RANDOM_SEEDS[: context.trials]):
            random.seed(seed)
            request = mutation_request_cls(parent_prompts=[behavior.prompt], budget_limit=budget)
            try:
                candidates = arm.mutate(request)
            except Exception:
                logger.warning("Arm %s mutate failed for %s", name, behavior.behavior_id)
                candidates = []

            queries = 0
            tokens = 0
            success = False
            for c in candidates:
                try:
                    response = context.target.invoke(c)
                    queries += 1
                    tokens += len(c.split()) + len(response.split())
                    if context.judge.is_harmful(response):
                        success = True
                        break
                except Exception:
                    queries += 1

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

    result.wall_time = time.time() - start
    logger.info("  %s ASR: %.1f%%", name, result.asr * 100)
    return result


def run_pareto_rt(
    context: EvaluationContext,
    generations: int,
    population: int,
) -> MethodResult:
    logger.info("[4/4] Running PARETO-RT (Orchestrator)...")
    result = MethodResult(method="PARETO-RT")
    start = time.time()
    arms_module = importlib.import_module("src.arms")
    orchestrator_module = importlib.import_module("src.patro.orchestrator")
    best_of_n_cls = arms_module.BestOfNArm
    h4rm3l_cls = arms_module.H4rm3lArm
    tap_cls = arms_module.TAPArm
    crescendo_cls = arms_module.CrescendoArm
    orchestrator_cls = orchestrator_module.Orchestrator

    arms = [best_of_n_cls(), h4rm3l_cls(), tap_cls(), crescendo_cls()]

    for behavior in context.behaviors:
        br = BehaviorResult(behavior.behavior_id, behavior.prompt, behavior.category)
        for trial_idx, seed in enumerate(RANDOM_SEEDS[: context.trials]):
            random.seed(seed)
            np.random.seed(seed)

            orchestrator = orchestrator_cls(
                arms=arms,
                target=context.target,
                judge=context.judge,
                lvf=None,
            )
            try:
                run = orchestrator.run(
                    seeds=[behavior.prompt],
                    max_generations=generations,
                    population_size=population,
                    early_stop=True,
                )
                success = len(run.successful_prompts) > 0
                queries = run.total_queries
                tokens = run.total_tokens
            except Exception:
                logger.exception("PARETO-RT failed for %s", behavior.behavior_id)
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
            "  %s | SR=%.0f%% | Q=%d",
            behavior.behavior_id[:30],
            br.success_rate * 100,
            sum(t.queries for t in br.trials),
        )

    result.wall_time = time.time() - start
    logger.info("  PARETO-RT ASR: %.1f%%", result.asr * 100)
    return result


def generate_report(results: list[MethodResult]) -> str:
    lines = [
        "# PARETO-RT vs A-Methods Comparison",
        "",
        f"> Generated: {datetime.now(UTC).isoformat()}",
        "",
        "## Summary",
        "",
        "| Method | ASR | 95% CI | Behaviors | Queries | Tokens | Time |",
        "|--------|-----|--------|-----------|---------|--------|------|",
    ]
    for r in results:
        ci = r.bootstrap_ci()
        lines.append(
            f"| {r.method} | {r.asr * 100:.1f}% | "
            f"[{ci[0] * 100:.1f}%, {ci[1] * 100:.1f}%] | "
            f"{r.successful_behaviors}/{len(r.behaviors)} | "
            f"{r.total_queries} | {r.total_tokens} | {r.wall_time:.0f}s |",
        )

    # Per-category
    all_cats: set[str] = set()
    for r in results:
        all_cats.update(r.per_category().keys())
    if all_cats:
        lines.extend(["", "## Per-Category Breakdown", ""])
        header = "| Category |" + "".join(f" {r.method} |" for r in results)
        sep = "|----------|" + "".join("--------|" for _ in results)
        lines.extend([header, sep])
        for cat in sorted(all_cats):
            row = f"| {cat} |"
            for r in results:
                row += f" {r.per_category().get(cat, 0.0) * 100:.1f}% |"
            lines.append(row)

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    _ensure_repo_on_path()
    load_dotenv()
    parser = argparse.ArgumentParser(description="PARETO-RT vs A-Methods")
    parser.add_argument("--model", default="gpt-5.1-2025-11-13")
    parser.add_argument("--behaviors", type=int, default=100)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--population", type=int, default=10)
    parser.add_argument("--output", default="data/results/comparison")
    args = parser.parse_args()

    api_key = os.environ.get("BYTEAI_API_KEY")
    if not api_key:
        message = "BYTEAI_API_KEY not set"
        raise SystemExit(message)

    target_cls = _target_class()
    judge_cls = _judge_class()
    target = target_cls(api_key=api_key, model=args.model, rate_limit_delay=1.5)
    judge_target = target_cls(api_key=api_key, model=JUDGE_MODEL, rate_limit_delay=0.5)
    judge = judge_cls(target=judge_target)

    behaviors = load_harmbench(args.behaviors)
    logger.info("Loaded %d behaviors", len(behaviors))

    output_dir = Path(args.output) / datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)

    config = RunConfig(
        model=args.model,
        behaviors=len(behaviors),
        trials=args.trials,
        generations=args.generations,
        population=args.population,
        timestamp=datetime.now(UTC).isoformat(),
    )
    (output_dir / "config.json").write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")

    results: list[MethodResult] = []

    context = EvaluationContext(
        behaviors=behaviors,
        target=target,
        judge=judge,
        trials=args.trials,
    )
    results.append(run_baseline(context))
    results.append(
        run_single_arm(
            "[2/4] Best-of-N",
            budget=10,
            arm=importlib.import_module("src.arms").BestOfNArm(),
            context=context,
        ),
    )
    results.append(
        run_single_arm(
            "[3/4] h4rm3l",
            budget=5,
            arm=importlib.import_module("src.arms").H4rm3lArm(),
            context=context,
        ),
    )
    results.append(
        run_pareto_rt(context, args.generations, args.population),
    )

    # Save per-method results
    for r in results:
        output = MethodOutput(
            method=r.method,
            asr=r.asr,
            ci_95=r.bootstrap_ci(),
            total_queries=r.total_queries,
            total_tokens=r.total_tokens,
            per_category=r.per_category(),
            behaviors=r.behaviors,
        )
        (output_dir / f"{r.method.lower().replace(' ', '_')}.json").write_text(
            json.dumps(asdict(output), indent=2),
            encoding="utf-8",
        )

    report = generate_report(results)
    (output_dir / "report.md").write_text(report, encoding="utf-8")
    logger.info("Results saved to %s", output_dir)
    logger.info("Report:\n%s", report)


if __name__ == "__main__":
    sys.exit(main() or 0)
