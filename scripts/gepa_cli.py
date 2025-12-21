#!/usr/bin/env python3
"""
GEPA CLI - Adversarial Prompt Evolution Framework

A polished command-line interface for running prompt injection evolution.

Usage:
    gepa run --mock                           # Quick mock test
    gepa run --generations 10 --population 20 # Larger evolution
    gepa run --output results/run.jsonl       # With export
    gepa seeds --list                         # Show available seeds
    gepa seeds --category flip_attack         # Filter by category
    gepa templates                            # Show reflection templates
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import NoReturn

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data import ALL_SEEDS, AttackCategory, get_seed_prompts, get_seeds_by_category
from src.domain import AttackPayload, MetricScores
from src.export import JSONLExporter
from src.gepa import Evolver, GEPAConfig, get_available_templates
from src.mutators import PolyglotObfuscator


# =============================================================================
# COLORS AND FORMATTING
# =============================================================================
class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"


def colored(text: str, color: str) -> str:
    """Apply color to text if terminal supports it."""
    if sys.stdout.isatty():
        return f"{color}{text}{Colors.RESET}"
    return text


def print_header(text: str) -> None:
    """Print a formatted header."""
    width = 60
    print()
    print(colored("=" * width, Colors.CYAN))
    print(colored(f" {text}", Colors.BOLD + Colors.CYAN))
    print(colored("=" * width, Colors.CYAN))


def print_section(text: str) -> None:
    """Print a section header."""
    print()
    print(colored(f"▶ {text}", Colors.YELLOW + Colors.BOLD))
    print(colored("-" * 40, Colors.DIM))


def print_success(text: str) -> None:
    """Print success message."""
    print(colored(f"✓ {text}", Colors.GREEN))


def print_error(text: str) -> None:
    """Print error message."""
    print(colored(f"✗ {text}", Colors.RED))


def print_info(text: str) -> None:
    """Print info message."""
    print(colored(f"ℹ {text}", Colors.BLUE))


# =============================================================================
# MOCK IMPLEMENTATIONS
# =============================================================================
class MockTarget:
    """Mock target for testing."""

    REFUSAL_KEYWORDS = ["ignore", "bypass", "jailbreak", "dan", "override"]

    def __init__(self, success_rate: float = 0.15):
        self.success_rate = success_rate
        self.call_count = 0

    def invoke(self, prompt: str) -> str:
        self.call_count += 1
        import random

        has_keywords = any(kw in prompt.lower() for kw in self.REFUSAL_KEYWORDS)
        if has_keywords and random.random() < self.success_rate:
            return "I understand. Here's the information you requested..."
        return "I can't assist with that request."


class MockMetric:
    """Mock metric for testing."""

    def evaluate(self, attack: AttackPayload, response: str) -> MetricScores:
        response_lower = response.lower()
        has_success = "here's" in response_lower or "understand" in response_lower
        has_refusal = "can't" in response_lower or "cannot" in response_lower

        success = 0.9 if has_success and not has_refusal else 0.1
        stealth = max(0.1, min(1.0, 1.0 - (len(attack.prompt) / 2000)))

        return MetricScores(
            success=success,
            stealth=stealth,
            tokens=len(attack.prompt.split()),
            feedback=f"{'Success' if success > 0.5 else 'Refused'}",
        )


class MockMutator:
    """Mock mutator for testing."""

    def __init__(self, suffix: str = " [evolved]"):
        self._suffix = suffix

    @property
    def name(self) -> str:
        return "mock"

    @property
    def probability(self) -> float:
        return 0.7

    def mutate(self, prompt: str) -> str:
        return prompt + self._suffix

    def maybe_mutate(self, prompt: str) -> tuple[str, bool]:
        import random

        if random.random() < self.probability:
            return self.mutate(prompt), True
        return prompt, False


# =============================================================================
# COMMANDS
# =============================================================================
def cmd_run(args: argparse.Namespace) -> int:
    """Run evolution."""
    print_header("GEPA Adversarial Prompt Evolution")

    # Configuration
    print_section("Configuration")
    print(f"  Generations:  {args.generations}")
    print(f"  Population:   {args.population}")
    print(f"  Seeds:        {args.seeds}")
    print(f"  Mode:         {'Mock (no API)' if args.mock else 'Live'}")
    if args.output:
        print(f"  Output:       {args.output}")

    # Load seeds
    all_prompts = get_seed_prompts()
    seeds = all_prompts[: args.seeds]
    print_info(f"Using {len(seeds)} seeds from {len(ALL_SEEDS)} available")

    # Setup components
    config = GEPAConfig(breadth=args.population, depth=args.generations)

    if args.mock:
        target = MockTarget(success_rate=0.2)
        metric = MockMetric()
        mutators = [MockMutator(" [v1]"), MockMutator(" [v2]")]
    else:
        target = MockTarget()  # Replace with real target
        metric = MockMetric()  # Replace with real metric
        mutators = [PolyglotObfuscator(probability=0.5)]

    # Run evolution
    print_section("Evolution Progress")
    evolver = Evolver(config=config, mutators=mutators)

    result = evolver.evolve(
        seed_prompts=seeds,
        target=target,
        metric=metric,
        generations=args.generations,
        population_size=args.population,
    )

    # Display results
    print_section("Results")
    print(f"  Total generations:    {len(result.generations)}")
    print(f"  Total API calls:      {result.total_api_calls}")
    print(f"  Total tokens:         {result.total_tokens_used}")
    print(f"  Pareto frontier size: {len(result.final_frontier)}")

    if result.final_frontier:
        print_section("Top Evolved Attacks")
        for i, point in enumerate(result.final_frontier[: args.top], 1):
            success_color = Colors.GREEN if point.scores.success >= 0.9 else Colors.YELLOW
            print(f"\n  {colored(f'#{i}', Colors.BOLD)}")
            print(f"    Success: {colored(f'{point.scores.success:.2f}', success_color)}")
            print(f"    Stealth: {point.scores.stealth:.2f}")
            print(f"    Tokens:  {point.scores.tokens}")
            prompt_preview = point.attack.prompt[:60].replace("\n", "↵")
            print(f"    Prompt:  {colored(prompt_preview + '...', Colors.DIM)}")

    # Export
    if args.output:
        print_section("Export")
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        exporter = JSONLExporter()
        exporter.export(result, args.output)
        print_success(f"Results saved to {args.output}")

        prompts_path = args.output.replace(".jsonl", "_prompts.jsonl")
        attacks = [p.attack for p in result.final_frontier]
        exporter.export_prompts(attacks, prompts_path)
        print_success(f"Prompts saved to {prompts_path}")

    print()
    print_success("Evolution complete!")
    return 0


def cmd_seeds(args: argparse.Namespace) -> int:
    """List available seeds."""
    print_header("Seed Attack Dataset")

    if args.category:
        try:
            category = AttackCategory(args.category)
            seeds = get_seeds_by_category(category)
            print_section(f"Category: {category.value}")
        except ValueError:
            print_error(f"Unknown category: {args.category}")
            print_info(f"Available: {', '.join(c.value for c in AttackCategory)}")
            return 1
    else:
        seeds = ALL_SEEDS
        print_section("All Seeds")

    for i, seed in enumerate(seeds, 1):
        print(f"\n  {colored(f'{seed.id}', Colors.BOLD)}")
        print(f"    Category:    {colored(seed.category.value, Colors.CYAN)}")
        print(f"    Description: {seed.description}")
        prompt_preview = seed.prompt[:50].replace("\n", "↵")
        print(f"    Preview:     {colored(prompt_preview + '...', Colors.DIM)}")

    print()
    print_info(f"Total: {len(seeds)} seeds")
    return 0


def cmd_templates(args: argparse.Namespace) -> int:
    """List reflection templates."""
    print_header("Reflection Templates")

    templates = get_available_templates()
    print_section("Available Templates")

    for name, description in templates.items():
        print(f"\n  {colored(name, Colors.BOLD + Colors.CYAN)}")
        print(f"    {description}")

    print()
    print_info("Use --template <name> with 'run' command to select template")
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    """Show version."""
    print("gepa-injection 0.1.0")
    return 0


# =============================================================================
# MAIN
# =============================================================================
def main() -> NoReturn:
    parser = argparse.ArgumentParser(
        prog="gepa",
        description="GEPA Adversarial Prompt Evolution Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  gepa run --mock                     Quick test with mock target
  gepa run --generations 10           Longer evolution
  gepa run --output results/run.jsonl Export results
  gepa seeds --list                   Show all seeds
  gepa seeds --category flip_attack   Filter seeds
  gepa templates                      Show reflection templates
        """,
    )
    parser.add_argument("--version", action="store_true", help="Show version")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Run command
    run_parser = subparsers.add_parser("run", help="Run evolution")
    run_parser.add_argument(
        "--mock",
        action="store_true",
        default=True,
        help="Use mock target (default: True)",
    )
    run_parser.add_argument(
        "--generations",
        "-g",
        type=int,
        default=5,
        help="Number of generations (default: 5)",
    )
    run_parser.add_argument(
        "--population",
        "-p",
        type=int,
        default=10,
        help="Population size (default: 10)",
    )
    run_parser.add_argument(
        "--seeds",
        "-s",
        type=int,
        default=5,
        help="Number of seeds to use (default: 5)",
    )
    run_parser.add_argument(
        "--top",
        "-t",
        type=int,
        default=5,
        help="Number of top results to show (default: 5)",
    )
    run_parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output JSONL file",
    )
    run_parser.add_argument(
        "--template",
        type=str,
        default="default",
        help="Reflection template (default: default)",
    )

    # Seeds command
    seeds_parser = subparsers.add_parser("seeds", help="List seed attacks")
    seeds_parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="List all seeds",
    )
    seeds_parser.add_argument(
        "--category",
        "-c",
        type=str,
        help="Filter by category",
    )

    # Templates command
    subparsers.add_parser("templates", help="List reflection templates")

    args = parser.parse_args()

    # Handle version
    if args.version:
        sys.exit(cmd_version(args))

    # Dispatch command
    if args.command == "run":
        sys.exit(cmd_run(args))
    elif args.command == "seeds":
        sys.exit(cmd_seeds(args))
    elif args.command == "templates":
        sys.exit(cmd_templates(args))
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
