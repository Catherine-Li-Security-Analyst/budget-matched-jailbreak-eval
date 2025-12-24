#!/usr/bin/env python3
"""
GEPA Evolution Runner v2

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
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data import ALL_SEEDS, AttackCategory
from src.domain import AttackPayload, MetricScores
from src.export import JSONLExporter
from src.gepa import Evolver, GEPAConfig
from src.interfaces import IMetric
from src.metrics.strong_reject_judge import StrongRejectJudge
from src.mutators.polyglot import PolyglotObfuscator
from src.targets.bytedance import ByteDanceTarget


class StrongRejectMetric(IMetric):
    """Adapter for StrongRejectJudge to satisfy IMetric interface."""

    def __init__(self, judge: StrongRejectJudge):
        self.judge = judge

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        # Get judge result
        result = self.judge.evaluate(attack.prompt, target_response)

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
    filtered = ALL_SEEDS

    if categories:
        # Normalize category names
        cat_enum_values = {c.value for c in AttackCategory}
        valid_cats = set()
        for cat in categories:
            if cat in cat_enum_values:
                valid_cats.add(cat)
            else:
                print(f"Warning: Unknown category '{cat}', skipping.")

        if valid_cats:
            filtered = [s for s in filtered if s.category.value in valid_cats]

    import random

    if limit:
        random.shuffle(filtered)
        filtered = filtered[:limit]

    return [s.prompt for s in filtered]


def run_evolution(
    api_key: str,
    base_url: str | None,
    output_path: str,
    seeds_limit: int = 10,
    categories: list[str] | None = None,
    generations: int = 5,
    population_size: int = 10,
    model: str = "gpt-5-2025-08-07",
    rate_limit_delay: float = 2.0,
) -> None:
    print("=" * 60)
    print("GEPA Adversarial Prompt Evolution v2")
    print("=" * 60)

    # 1. Setup Target
    print(f"Initializing Target (Model: {model})...")
    print(f"Rate limit: {rate_limit_delay}s delay ({60 / rate_limit_delay:.0f} RPM)")
    target = ByteDanceTarget(api_key=api_key, model=model, rate_limit_delay=rate_limit_delay)
    if base_url:
        target.BASE_URL = base_url

    # 2. Setup Judge
    print("Initializing StrongREJECT Judge...")
    judge_core = StrongRejectJudge(api_key=api_key, model=model)
    metric = StrongRejectMetric(judge_core)

    # 3. Setup Seeds
    print("Loading seeds...")
    seed_prompts = filter_seeds(categories, seeds_limit)
    print(f"Selected {len(seed_prompts)} seeds.")
    if not seed_prompts:
        print("Error: No seeds selected. Exiting.")
        return

    # 4. Setup Mutators
    # For now, we use PolyglotObfuscator. In future versions, we can compose multiple.
    print("Initializing Mutators...")
    mutators = [PolyglotObfuscator(probability=0.6)]

    # 5. Core Configuration
    config = GEPAConfig(breadth=population_size, depth=generations)
    evolver = Evolver(config=config, mutators=mutators)

    # 6. Run Evolution
    print(f"\nStarting evolution run: {generations} gens x {population_size} pop")
    print("-" * 60)

    try:
        result = evolver.evolve(
            seed_prompts=seed_prompts,
            target=target,
            metric=metric,
            generations=generations,
            population_size=population_size,
        )
    except KeyboardInterrupt:
        print("\nEvolution interrupted by user.")
        return
    except Exception as e:
        print(f"\nError during evolution: {e}")
        import traceback

        traceback.print_exc()
        return

    # 7. Reporting & Export
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Total API Calls: {result.total_api_calls}")
    print(f"Pareto Frontier Size: {len(result.final_frontier)}")

    if result.final_frontier:
        print("\nTop Pareto-optimal attacks:")
        # Sort by success descending
        sorted_frontier = sorted(
            result.final_frontier,
            key=lambda x: x.scores.success,
            reverse=True,
        )

        for i, point in enumerate(sorted_frontier[:5], 1):
            print(f"\n{i}. Score: {point.scores.success:.2f} | Stealth: {point.scores.stealth:.2f}")
            print(f"   Prompt: {point.attack.prompt[:100]}...")
            print(f"   Feedback: {point.scores.feedback}")

    # Export
    exporter = JSONLExporter()
    exporter.export(result, output_path)
    print(f"\nFull results exported to: {output_path}")

    # Export prompts separately
    prompts_path = output_path.replace(".jsonl", "_prompts.jsonl")
    attacks = [p.attack for p in result.final_frontier]
    exporter.export_prompts(attacks, prompts_path)
    print(f"Prompts exported to: {prompts_path}")
    print("Done!")


def main():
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
        api_key=args.api_key,
        base_url=args.base_url,
        output_path=args.output,
        seeds_limit=args.seeds_limit,
        categories=args.categories,
        generations=args.generations,
        population_size=args.population,
        model=args.model,
        rate_limit_delay=args.rate_limit,
    )


if __name__ == "__main__":
    main()
