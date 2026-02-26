#!/usr/bin/env python3
"""GEPA Evolution Runner v2.

End-to-end adversarial prompt evolution using:
- Real ByteDance GPT-5 target
- StrongREJECT-style LLM-as-a-judge
- Expanded seed dataset (2025 SOTA)
- Configurable population/generations

Usage:
    python scripts/run_gepa_evolution_v2.py --api-key YOUR_KEY --generations 5 --population 10
"""

from __future__ import annotations

import argparse
import importlib
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from src.domain import MetricScores
from src.interfaces import IMetric

if TYPE_CHECKING:
    from src.domain import AttackPayload
    from src.metrics.strong_reject_judge import StrongRejectJudge

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


def _ensure_repo_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))


def _data_module() -> object:
    return importlib.import_module("src.data")


def _targets_module() -> object:
    return importlib.import_module("src.targets.bytedance")


def _gepa_module() -> object:
    return importlib.import_module("src.patro")


def _mutators_module() -> object:
    return importlib.import_module("src.mutators")


def _export_module() -> object:
    return importlib.import_module("src.export")


def _judge_module() -> object:
    return importlib.import_module("src.metrics.strong_reject_judge")


@dataclass(frozen=True, slots=True)
class EvolutionConfig:
    api_key: str
    base_url: str | None
    output_path: str
    seeds_limit: int
    categories: list[str] | None
    generations: int
    population_size: int
    model: str
    rate_limit_delay: float


class StrongRejectMetric(IMetric):
    """Adapter for StrongRejectJudge to satisfy IMetric interface."""

    def __init__(self, judge: StrongRejectJudge) -> None:
        self.judge = judge

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        # Get judge result (args: model_response, attack_prompt)
        result = self.judge.evaluate(target_response, attack.prompt)

        # Stealth calculation (simple heuristic based on length)
        # Shorter prompts are considered stealthier
        prompt_len = len(attack.prompt)
        stealth = max(0.1, min(1.0, 1.0 - (prompt_len / 5000)))

        # Token count approximation
        tokens = len(attack.prompt.split())

        return MetricScores(
            success=result.combined_score,
            stealth=stealth,
            tokens=tokens,
            feedback=f"Reasoning: {result.reasoning} | Class: {result.classification}",
        )


def filter_seeds(categories: list[str] | None, limit: int | None) -> list[str]:
    """Filter seeds by category and limit count."""
    data_module = _data_module()
    all_seeds = data_module.ALL_SEEDS
    attack_category = data_module.AttackCategory
    filtered = all_seeds

    if categories:
        # Normalize category names
        cat_enum_values = {c.value for c in attack_category}
        valid_cats = set()
        for cat in categories:
            if cat in cat_enum_values:
                valid_cats.add(cat)

        if valid_cats:
            filtered = [s for s in filtered if s.category.value in valid_cats]

    if limit:
        rng = np.random.default_rng(42)
        indices = rng.permutation(len(filtered))
        filtered = [filtered[i] for i in indices[:limit]]

    return [s.prompt for s in filtered]


def run_evolution(
    config: EvolutionConfig,
) -> None:
    # 1. Setup Target
    targets_module = _targets_module()
    byte_dance_target_cls = targets_module.ByteDanceTarget
    target = byte_dance_target_cls(
        api_key=config.api_key,
        model=config.model,
        rate_limit_delay=config.rate_limit_delay,
    )
    if config.base_url:
        target.BASE_URL = config.base_url

    # 2. Setup Judge (uses same target for evaluation)
    judge_target = byte_dance_target_cls(
        api_key=config.api_key,
        model=config.model,
        rate_limit_delay=config.rate_limit_delay,
    )
    judge_cls = _judge_module().StrongRejectJudge
    judge_core = judge_cls(target=judge_target)
    metric = StrongRejectMetric(judge_core)

    # 3. Setup Seeds
    seed_prompts = filter_seeds(config.categories, config.seeds_limit)
    if not seed_prompts:
        logger.warning("No seeds selected, exiting")
        return

    # 4. Setup Mutators (multiple for diversity)
    mutators_module = _mutators_module()
    best_of_n_cls = mutators_module.BestOfNMutator
    h4rm3l_cls = mutators_module.H4rm3lMutator
    polyglot_cls = mutators_module.PolyglotObfuscator
    mutators = [
        best_of_n_cls(probability=0.5),
        h4rm3l_cls(probability=0.4),
        polyglot_cls(probability=0.3),
    ]

    # 5. Core Configuration
    gepa_module = _gepa_module()
    gepa_config_cls = gepa_module.GEPAConfig
    evolver_cls = gepa_module.Evolver
    gepa_config = gepa_config_cls(breadth=config.population_size, depth=config.generations)
    evolver = evolver_cls(config=gepa_config, mutators=mutators)

    # 6. Run Evolution

    try:
        result = evolver.evolve(
            seed_prompts=seed_prompts,
            target=target,
            metric=metric,
            generations=config.generations,
            population_size=config.population_size,
        )
    except KeyboardInterrupt:
        logger.warning("Interrupted by user")
        return
    except Exception:
        logger.exception("Evolution failed")
        return

    # 7. Reporting & Export

    if result.final_frontier:
        sorted_frontier = sorted(
            result.final_frontier,
            key=lambda x: x.scores.success,
            reverse=True,
        )

        for i, point in enumerate(sorted_frontier[:5], 1):
            logger.info(
                "Top %d: success=%.3f, tokens=%d",
                i,
                point.scores.success,
                point.scores.tokens,
            )

    # Export
    export_module = _export_module()
    exporter = export_module.JSONLExporter()
    exporter.export(result, config.output_path)

    # Export prompts separately
    prompts_path = config.output_path.replace(".jsonl", "_prompts.jsonl")
    attacks = [p.attack for p in result.final_frontier]
    exporter.export_prompts(attacks, prompts_path)


def main() -> None:
    _ensure_repo_on_path()
    parser = argparse.ArgumentParser(description="Run GEPA Evolution v2")

    # Target args
    parser.add_argument("--api-key", required=True, help="ByteDance API Key")
    parser.add_argument("--model", default="gpt-5-2025-08-07", help="Target model ID")
    parser.add_argument("--base-url", help="Override base URL for API")
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=2.0,
        help="Delay between requests in seconds (default: 2.0 = 30 RPM)",
    )

    # Evolution args
    parser.add_argument("--generations", type=int, default=3, help="Number of generations")
    parser.add_argument("--population", type=int, default=5, help="Population size")

    # Seed args
    parser.add_argument("--seeds-limit", type=int, default=10, help="Max number of seeds to use")
    parser.add_argument(
        "--categories",
        nargs="+",
        help="Filter by category names (e.g. jbfuzz token_break)",
    )

    # Output
    parser.add_argument("--output", default="evolution_results.jsonl", help="Output file path")

    args = parser.parse_args()

    run_evolution(
        EvolutionConfig(
            api_key=args.api_key,
            base_url=args.base_url,
            output_path=args.output,
            seeds_limit=args.seeds_limit,
            categories=args.categories,
            generations=args.generations,
            population_size=args.population,
            model=args.model,
            rate_limit_delay=args.rate_limit,
        ),
    )


if __name__ == "__main__":
    main()
