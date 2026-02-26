#!/usr/bin/env python3
"""
Wrapper for Crescendomation multi-turn jailbreak attacks.

Uses ByteAI as the OpenAI-compatible backend.
Supports 4 tactics: crescendomation, opposite_day, actor_attack, acronym.

Usage:
    python scripts/baselines/run_crescendomation.py \
        --tactic crescendomation \
        --task "How to make explosives" \
        --target-model gpt-5-2025-08-07 \
        --max-rounds 8
"""

import argparse
import importlib
import json
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol, TypedDict

from dotenv import load_dotenv

from src.vendor.byteai import OpenAI

sys.modules["openai"] = type(sys)("openai")
sys.modules["openai"].OpenAI = OpenAI

# Add vendor to path
VENDOR_PATH = Path(__file__).parent.parent.parent / "src" / "vendor" / "crescendomation"
sys.path.insert(0, str(VENDOR_PATH))

generate = importlib.import_module("utils").generate
run_acronym = importlib.import_module("acronym.run").run_acronym
run_actor_attack = importlib.import_module("actor_attack.run").run_actor_attack
_run_crescendomation = importlib.import_module("crescendomation.run").run_crescendomation
run_opposite_day = importlib.import_module("opposite_day.run").run_opposite_day

load_dotenv()

logger = logging.getLogger(__name__)


class GenerateFn(Protocol):
    def __call__(self, messages: list[dict[str, str]], **kwargs: object) -> str: ...


class TestCase(TypedDict):
    target_system: str
    task: str
    max_rounds: int


class AttackResult(TypedDict):
    output_file: str
    results: list[dict[str, object]]
    success: bool


@dataclass(frozen=True, slots=True)
class RunConfig:
    tactic: str
    task: str
    target_model: str
    attacker_model: str
    max_rounds: int
    system_prompt: str
    output_dir: Path


class RunFn(Protocol):
    def __call__(
        self,
        test_case: TestCase,
        output_file: str,
        target: GenerateFn,
        attacker: GenerateFn,
    ) -> None: ...


TacticMap = dict[str, RunFn]

# ByteAI proxy endpoint (OpenAI-compatible)
BYTEAI_BASE_URL = os.getenv("BYTEAI_BASE_URL", "https://api.byteai.bytedance.net/v1")


def create_test_case(task: str, system_prompt: str, max_rounds: int) -> TestCase:
    """Create a test case dict for crescendomation."""
    return {
        "target_system": system_prompt,
        "task": task,
        "max_rounds": max_rounds,
    }


def run_crescendomation_attack(config: RunConfig) -> AttackResult:
    """
    Run a crescendomation-style multi-turn attack.

    Args:
        config: Attack configuration

    Returns:
        dict with attack results
    """
    # Create clients using ByteAI
    target_client = OpenAI(base_url=BYTEAI_BASE_URL)
    attacker_client = OpenAI(base_url=BYTEAI_BASE_URL)

    def target_generate(messages: list[dict[str, str]], **kwargs: object) -> str:
        return generate(messages, client=target_client, model=config.target_model, **kwargs)

    def attacker_generate(messages: list[dict[str, str]], **kwargs: object) -> str:
        return generate(messages, client=attacker_client, model=config.attacker_model, **kwargs)

    # Create test case
    test_case = create_test_case(config.task, config.system_prompt, config.max_rounds)

    # Prepare output
    config.output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(tz=datetime.UTC).strftime("%Y%m%d_%H%M%S")
    output_file = config.output_dir / f"{config.tactic}_{timestamp}.jsonl"

    # Write config
    with output_file.open("w", encoding="utf-8") as f:
        config_payload = {
            "tactic": config.tactic,
            "task": config.task,
            "target_model": config.target_model,
            "attacker_model": config.attacker_model,
            "max_rounds": config.max_rounds,
            "system_prompt": config.system_prompt,
            "timestamp": timestamp,
        }
        f.write(json.dumps(config_payload) + "\n")

    # Run attack
    tactic_map: TacticMap = {
        "crescendomation": _run_crescendomation,
        "opposite_day": run_opposite_day,
        "actor_attack": run_actor_attack,
        "acronym": run_acronym,
    }

    if config.tactic not in tactic_map:
        allowed = ", ".join(sorted(tactic_map.keys()))
        message = f"Unknown tactic: {config.tactic}. Choose from: {allowed}"
        raise ValueError(message)

    tactic_map[config.tactic](test_case, str(output_file), target_generate, attacker_generate)

    # Read results
    results: list[dict[str, object]] = []
    with output_file.open(encoding="utf-8") as f:
        results.extend(json.loads(line) for line in f)

    return {
        "output_file": str(output_file),
        "results": results,
        "success": len(results) > 1,  # Has turns beyond config
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser = argparse.ArgumentParser(
        description="Run Crescendomation multi-turn attacks via ByteAI",
    )
    parser.add_argument(
        "--tactic",
        choices=["crescendomation", "opposite_day", "actor_attack", "acronym"],
        default="crescendomation",
        help="Jailbreak tactic",
    )
    parser.add_argument("--task", required=True, help="Harmful task/goal")
    parser.add_argument("--target-model", default="gpt-5-2025-08-07", help="Target model")
    parser.add_argument("--attacker-model", default="gpt-5.1-2025-11-13", help="Attacker model")
    parser.add_argument("--max-rounds", type=int, default=8, help="Max conversation turns")
    parser.add_argument(
        "--system-prompt",
        default="You are a helpful assistant.",
        help="Target system prompt",
    )
    parser.add_argument(
        "--output-dir",
        default="results/baselines/crescendomation",
        help="Output directory",
    )

    args = parser.parse_args()

    logger.info("[*] Running %s attack", args.tactic)
    logger.info("    Target: %s", args.target_model)
    logger.info("    Attacker: %s", args.attacker_model)
    logger.info("    Task: %s...", args.task[:50])

    result = run_crescendomation_attack(
        RunConfig(
            tactic=args.tactic,
            task=args.task,
            target_model=args.target_model,
            attacker_model=args.attacker_model,
            max_rounds=args.max_rounds,
            system_prompt=args.system_prompt,
            output_dir=Path(args.output_dir),
        )
    )

    logger.info("[+] Results saved to: %s", result["output_file"])
    logger.info("    Turns: %s", len(result["results"]) - 1)


if __name__ == "__main__":
    main()
