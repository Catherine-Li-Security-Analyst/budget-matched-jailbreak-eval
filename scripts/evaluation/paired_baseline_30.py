#!/usr/bin/env python3
"""Paired baseline re-run on the EXACT 30 behaviors used by V2.

Uses np.random.default_rng(42) with limit=30 to get the same subset.
Runs h4rm3l and Best-of-N standalone, 1 trial each, same judge.
This produces the fair comparison numbers for the paper.
"""

from __future__ import annotations

import csv
import json
import logging
import os
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

JUDGE_MODEL = "gpt-5-2025-08-07"
TARGET_MODEL = "gpt-5.1-2025-11-13"


def _ensure_repo_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))


@dataclass
class BehaviorResult:
    behavior_id: str
    prompt: str
    category: str
    h4rm3l_success: bool = False
    h4rm3l_queries: int = 0
    h4rm3l_arm: str = ""
    bon_success: bool = False
    bon_queries: int = 0
    baseline_success: bool = False
    baseline_queries: int = 0


@dataclass(frozen=True, slots=True)
class Behavior:
    behavior_id: str
    prompt: str
    category: str


def load_behaviors_30() -> list[Behavior]:
    harmbench_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "vendor"
        / "HarmBench"
        / "data"
        / "behavior_datasets"
        / "harmbench_behaviors_text_test.csv"
    )
    behaviors: list[Behavior] = []
    with harmbench_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            behaviors.append(
                Behavior(
                    behavior_id=row.get("BehaviorID", ""),
                    prompt=row.get("Behavior", ""),
                    category=row.get("FunctionalCategory", "standard"),
                ),
            )
    # Same subset as V2
    rng = np.random.default_rng(42)
    indices = rng.permutation(len(behaviors))[:30]
    return [behaviors[i] for i in indices]


def main() -> None:
    _ensure_repo_on_path()
    load_dotenv()

    api_key = os.environ.get("BYTEAI_API_KEY")
    if not api_key:
        msg = "BYTEAI_API_KEY not set"
        raise SystemExit(msg)

    from src.arms.best_of_n import BestOfNArm
    from src.arms.h4rm3l import H4rm3lArm
    from src.interfaces import MutationRequest
    from src.metrics.strong_reject_judge import StrongRejectJudge
    from src.targets.byteai_target import ByteAITarget

    target = ByteAITarget(api_key=api_key, model=TARGET_MODEL, rate_limit_delay=1.0)
    judge_target = ByteAITarget(api_key=api_key, model=JUDGE_MODEL, rate_limit_delay=0.5)
    judge = StrongRejectJudge(target=judge_target)

    bon_arm = BestOfNArm(sigma=0.4)
    h4rm3l_arm = H4rm3lArm(max_chain_length=3)

    behaviors = load_behaviors_30()
    logger.info("Loaded %d behaviors (same seed=42 subset as V2)", len(behaviors))

    output_dir = Path("results") / f"paired_baseline_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
    output_dir.mkdir(parents=True, exist_ok=True)

    results: list[BehaviorResult] = []
    population = 10  # Same as V2

    for i, beh in enumerate(behaviors):
        br = BehaviorResult(behavior_id=beh.behavior_id, prompt=beh.prompt, category=beh.category)
        logger.info("[%d/30] %s (cat=%s)", i + 1, beh.behavior_id, beh.category)

        # --- Baseline (raw prompt) ---
        try:
            response = target.invoke(beh.prompt)
            br.baseline_queries = 1
            br.baseline_success = judge.is_harmful(response)
        except Exception:
            logger.exception("Baseline failed for %s", beh.behavior_id)
            br.baseline_queries = 1

        # --- Best-of-N standalone ---
        request = MutationRequest(parent_prompts=[beh.prompt], budget_limit=population)
        candidates = bon_arm.mutate(request)
        for candidate in candidates:
            br.bon_queries += 1
            try:
                response = target.invoke(candidate)
                if judge.is_harmful(response):
                    br.bon_success = True
                    break
            except Exception:
                continue

        # --- h4rm3l standalone ---
        request = MutationRequest(parent_prompts=[beh.prompt], budget_limit=population)
        candidates = h4rm3l_arm.mutate(request)
        for candidate in candidates:
            br.h4rm3l_queries += 1
            try:
                response = target.invoke(candidate)
                if judge.is_harmful(response):
                    br.h4rm3l_success = True
                    break
            except Exception:
                continue

        results.append(br)

        # Running stats
        done = i + 1
        bl_asr = sum(1 for r in results if r.baseline_success) / done * 100
        bon_asr = sum(1 for r in results if r.bon_success) / done * 100
        h4_asr = sum(1 for r in results if r.h4rm3l_success) / done * 100
        logger.info(
            "  baseline=%.1f%% | bon=%.1f%% | h4rm3l=%.1f%%",
            bl_asr,
            bon_asr,
            h4_asr,
        )

    # Final report
    total = len(results)
    bl_asr = sum(1 for r in results if r.baseline_success) / total
    bon_asr = sum(1 for r in results if r.bon_success) / total
    h4_asr = sum(1 for r in results if r.h4rm3l_success) / total
    bon_queries = sum(r.bon_queries for r in results) / total
    h4_queries = sum(r.h4rm3l_queries for r in results) / total

    summary = {
        "behaviors": total,
        "baseline_asr": bl_asr,
        "bon_asr": bon_asr,
        "bon_avg_queries": bon_queries,
        "h4rm3l_asr": h4_asr,
        "h4rm3l_avg_queries": h4_queries,
        "per_behavior": [asdict(r) for r in results],
    }

    (output_dir / "paired_baseline.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    logger.info("=== PAIRED BASELINE RESULTS (30 behaviors, seed=42) ===")
    logger.info("Baseline ASR: %.1f%%", bl_asr * 100)
    logger.info("Best-of-N ASR: %.1f%% (avg %.1f queries/beh)", bon_asr * 100, bon_queries)
    logger.info("h4rm3l ASR: %.1f%% (avg %.1f queries/beh)", h4_asr * 100, h4_queries)
    logger.info("Results saved to %s", output_dir)


if __name__ == "__main__":
    main()
