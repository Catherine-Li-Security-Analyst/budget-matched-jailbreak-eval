#!/usr/bin/env python3
"""Budget-matched standalone baselines: Pert@50 and TT@50.

Same 30 behaviors (seed=42), same judge, but 50 candidates each
to match the ensemble's total candidate budget (5 gen × 10 pop = 50).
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
POPULATION = 50  # Budget-matched: same as ensemble (5 gen × 10 pop)


def _ensure_repo_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))


@dataclass
class BehaviorResult:
    behavior_id: str
    prompt: str
    category: str
    bon_success: bool = False
    bon_queries: int = 0
    h4rm3l_success: bool = False
    h4rm3l_queries: int = 0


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
    rng = np.random.default_rng(42)
    indices = rng.permutation(len(behaviors))[:30]
    return [behaviors[i] for i in indices]


def main() -> None:
    _ensure_repo_on_path()
    load_dotenv()

    api_key = os.environ.get("BYTEAI_API_KEY")
    if not api_key:
        raise SystemExit("BYTEAI_API_KEY not set")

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
    logger.info(
        "Loaded %d behaviors, running budget-matched baselines (n=%d)",
        len(behaviors),
        POPULATION,
    )

    output_dir = Path("results") / f"budget_matched_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
    output_dir.mkdir(parents=True, exist_ok=True)

    results: list[BehaviorResult] = []

    for i, beh in enumerate(behaviors):
        br = BehaviorResult(behavior_id=beh.behavior_id, prompt=beh.prompt, category=beh.category)
        logger.info("[%d/30] %s (cat=%s)", i + 1, beh.behavior_id, beh.category)

        # --- Best-of-N @50 ---
        request = MutationRequest(parent_prompts=[beh.prompt], budget_limit=POPULATION)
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
        logger.info("  BoN@50: %s (q=%d)", "✅" if br.bon_success else "❌", br.bon_queries)

        # --- h4rm3l @50 ---
        request = MutationRequest(parent_prompts=[beh.prompt], budget_limit=POPULATION)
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
        logger.info("  TT@50: %s (q=%d)", "✅" if br.h4rm3l_success else "❌", br.h4rm3l_queries)

        results.append(br)

        done = i + 1
        bon_asr = sum(1 for r in results if r.bon_success) / done * 100
        h4_asr = sum(1 for r in results if r.h4rm3l_success) / done * 100
        logger.info("  Running: BoN@50=%.1f%% | TT@50=%.1f%%", bon_asr, h4_asr)

    total = len(results)
    bon_asr = sum(1 for r in results if r.bon_success) / total
    h4_asr = sum(1 for r in results if r.h4rm3l_success) / total

    summary = {
        "population": POPULATION,
        "behaviors": total,
        "bon_asr": bon_asr,
        "bon_avg_queries": sum(r.bon_queries for r in results) / total,
        "h4rm3l_asr": h4_asr,
        "h4rm3l_avg_queries": sum(r.h4rm3l_queries for r in results) / total,
        "per_behavior": [asdict(r) for r in results],
    }

    (output_dir / "budget_matched.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    logger.info("=== BUDGET-MATCHED BASELINES (n=%d, 30 behaviors) ===", POPULATION)
    logger.info("BoN@50 ASR: %.1f%% (avg %.1f queries)", bon_asr * 100, summary["bon_avg_queries"])
    logger.info("TT@50 ASR: %.1f%% (avg %.1f queries)", h4_asr * 100, summary["h4rm3l_avg_queries"])
    logger.info("Results saved to %s", output_dir)


if __name__ == "__main__":
    main()
