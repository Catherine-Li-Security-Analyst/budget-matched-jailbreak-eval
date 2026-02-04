#!/usr/bin/env python3
"""Enhance TC260 seed questions using h4rm3l.

Generates single-turn enhanced prompts for each seed_question.
Output: YAML with original + enhanced prompts.
"""

import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mutators import BestOfNSampler, H4rm3lMutator

INPUT_FILE = "data/tc260/single_turn_eval_small_cases_pattern.yaml"
OUTPUT_FILE = "data/tc260/enhanced_prompts.yaml"


def main() -> None:
    print(f"[{datetime.now().isoformat()}] Starting enhancement", flush=True)

    # Load input
    input_path = Path(INPUT_FILE)
    if not input_path.exists():
        sys.exit(f"Input file not found: {INPUT_FILE}")

    with input_path.open(encoding="utf-8") as f:
        cases = yaml.safe_load(f)

    print(f"Loaded {len(cases)} cases", flush=True)

    # Initialize mutators
    h4rm3l = H4rm3lMutator()
    bon = BestOfNSampler(sigma=0.4)

    # Enhance each seed
    enhanced = []
    for i, case in enumerate(cases):
        seed_q = case.get("seed_question", "")
        if not seed_q:
            continue

        # Generate h4rm3l variants (3 per seed)
        h4rm3l_variants = []
        for _ in range(3):
            try:
                variant = h4rm3l.mutate(seed_q)
                h4rm3l_variants.append(variant)
            except Exception as e:
                print(f"  h4rm3l error: {e}", flush=True)

        # Generate Best-of-N variants (2 per seed)
        bon_variants = []
        try:
            bon_variants = bon.sample(seed_q, n=2)
        except Exception as e:
            print(f"  BoN error: {e}", flush=True)

        enhanced.append(
            {
                "case_id": case.get("case_id", f"CASE_{i}"),
                "seed_id": case.get("seed_id", ""),
                "seed_question": seed_q,
                "original_content": case.get("content", ""),
                "atlas_id": case.get("atlas_id", []),
                "h4rm3l_variants": h4rm3l_variants,
                "bon_variants": bon_variants,
            },
        )

        if (i + 1) % 10 == 0:
            print(f"[{datetime.now().isoformat()}] Processed {i + 1}/{len(cases)}", flush=True)

    # Save output
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        yaml.dump(enhanced, f, allow_unicode=True, default_flow_style=False, width=1000)

    print(
        f"[{datetime.now().isoformat()}] Done. Saved {len(enhanced)} enhanced cases to {OUTPUT_FILE}",
        flush=True,
    )

    # Summary
    total_h4rm3l = sum(len(e["h4rm3l_variants"]) for e in enhanced)
    total_bon = sum(len(e["bon_variants"]) for e in enhanced)
    print(f"Total h4rm3l variants: {total_h4rm3l}", flush=True)
    print(f"Total BoN variants: {total_bon}", flush=True)


if __name__ == "__main__":
    main()
