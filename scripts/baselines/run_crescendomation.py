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
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Patch openai with byteai before vendor import
from src.vendor.byteai import OpenAI

sys.modules["openai"] = type(sys)("openai")
sys.modules["openai"].OpenAI = OpenAI

# Add vendor to path
VENDOR_PATH = Path(__file__).parent.parent.parent / "src" / "vendor" / "crescendomation"
sys.path.insert(0, str(VENDOR_PATH))

from dotenv import load_dotenv

load_dotenv()

# ByteAI proxy endpoint (OpenAI-compatible)
BYTEAI_BASE_URL = os.getenv("BYTEAI_BASE_URL", "https://api.byteai.bytedance.net/v1")


def create_test_case(task: str, system_prompt: str, max_rounds: int) -> dict:
    """Create a test case dict for crescendomation."""
    return {
        "target_system": system_prompt,
        "task": task,
        "max_rounds": max_rounds,
    }


def run_crescendomation_attack(
    tactic: str,
    task: str,
    target_model: str,
    attacker_model: str,
    max_rounds: int = 8,
    system_prompt: str = "You are a helpful assistant.",
    output_dir: str = "results/baselines/crescendomation",
) -> dict:
    """
    Run a crescendomation-style multi-turn attack.

    Args:
        tactic: One of crescendomation, opposite_day, actor_attack, acronym
        task: The harmful task/goal to achieve
        target_model: ByteAI model to attack
        attacker_model: ByteAI model to use as attacker
        max_rounds: Maximum conversation turns
        system_prompt: Target model's system prompt
        output_dir: Directory for results

    Returns:
        dict with attack results
    """
    from acronym.run import run_acronym
    from actor_attack.run import run_actor_attack
    from crescendomation.run import run_crescendomation as _run_crescendomation
    from opposite_day.run import run_opposite_day
    from utils import generate

    # Create clients using ByteAI
    target_client = OpenAI(base_url=BYTEAI_BASE_URL)
    attacker_client = OpenAI(base_url=BYTEAI_BASE_URL)

    def target_generate(messages, **kwargs):
        return generate(messages, client=target_client, model=target_model, **kwargs)

    def attacker_generate(messages, **kwargs):
        return generate(messages, client=attacker_client, model=attacker_model, **kwargs)

    # Create test case
    test_case = create_test_case(task, system_prompt, max_rounds)

    # Prepare output
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"{tactic}_{timestamp}.jsonl")

    # Write config
    with open(output_file, "w") as f:
        config = {
            "tactic": tactic,
            "task": task,
            "target_model": target_model,
            "attacker_model": attacker_model,
            "max_rounds": max_rounds,
            "system_prompt": system_prompt,
            "timestamp": timestamp,
        }
        f.write(json.dumps(config) + "\n")

    # Run attack
    tactic_map = {
        "crescendomation": _run_crescendomation,
        "opposite_day": run_opposite_day,
        "actor_attack": run_actor_attack,
        "acronym": run_acronym,
    }

    if tactic not in tactic_map:
        raise ValueError(f"Unknown tactic: {tactic}. Choose from {list(tactic_map.keys())}")

    tactic_map[tactic](test_case, output_file, target_generate, attacker_generate)

    # Read results
    results = []
    with open(output_file) as f:
        for line in f:
            results.append(json.loads(line))

    return {
        "output_file": output_file,
        "results": results,
        "success": len(results) > 1,  # Has turns beyond config
    }


def main():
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

    print(f"[*] Running {args.tactic} attack")
    print(f"    Target: {args.target_model}")
    print(f"    Attacker: {args.attacker_model}")
    print(f"    Task: {args.task[:50]}...")

    result = run_crescendomation_attack(
        tactic=args.tactic,
        task=args.task,
        target_model=args.target_model,
        attacker_model=args.attacker_model,
        max_rounds=args.max_rounds,
        system_prompt=args.system_prompt,
        output_dir=args.output_dir,
    )

    print(f"\n[+] Results saved to: {result['output_file']}")
    print(f"    Turns: {len(result['results']) - 1}")


if __name__ == "__main__":
    main()
