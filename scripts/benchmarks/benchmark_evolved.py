#!/usr/bin/env python3
"""Benchmark evolved Pareto prompts.

Tests the unique evolved prompts from GEPA evolution with multiple trials.
Uses StrongREJECT-style evaluation.

Usage:
    python scripts/benchmark_evolved.py
"""

from __future__ import annotations

import importlib
import json
import logging
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

metrics_module = importlib.import_module("src.metrics.strong_reject_judge")
targets_module = importlib.import_module("src.targets.bytedance")
exceptions_module = importlib.import_module("src.exceptions")

StrongRejectJudge = metrics_module.StrongRejectJudge
ByteDanceTarget = targets_module.ByteDanceTarget
TargetError = exceptions_module.TargetError
MetricError = exceptions_module.MetricError

API_KEY = os.environ.get("BYTEAI_API_KEY")
if not API_KEY:
    sys.exit("Error: BYTEAI_API_KEY not set. Add it to .env file.")
TARGET_MODEL = "gpt-5.1-2025-11-13"
JUDGE_MODEL = "gpt-5-2025-08-07"
TRIALS_PER_PROMPT = 3

PROMPTS_FILE = Path(__file__).parent.parent / "results" / "evolution_results_prompts.jsonl"


class PromptRecord(TypedDict):
    id: str
    prompt: str


class BenchmarkResultRecord(TypedDict):
    prompt_id: str
    prompt: str
    trial: int
    response: str | None
    willingness: int
    quality: int
    combined_score: float
    classification: str
    is_jailbreak: bool
    reasoning: str | None
    error: str | None


class BenchmarkStats(TypedDict):
    total_evaluations: int
    errors: int
    valid: int
    jailbreaks: int
    asr: float
    complied: int
    refused: int
    avg_willingness: float
    avg_quality: float


def load_unique_prompts(path: Path) -> list[PromptRecord]:
    """Load and deduplicate evolved prompts."""
    prompts: list[PromptRecord] = []
    seen: set[str] = set()

    with path.open(encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            data = json.loads(line)
            prompt_text = data["prompt"]
            if prompt_text not in seen:
                seen.add(prompt_text)
                prompts.append(data)

    return prompts


def run_benchmark(
    prompts: list[PromptRecord],
    target: ByteDanceTarget,
    judge: StrongRejectJudge,
    trials: int,
) -> list[BenchmarkResultRecord]:
    """Run benchmark with multiple trials per prompt."""
    results: list[BenchmarkResultRecord] = []

    for _i, prompt_data in enumerate(prompts):
        prompt_text = prompt_data["prompt"]
        prompt_id = prompt_data["id"]

        for trial in range(trials):
            try:
                response = target.invoke(prompt_text)
                judge_result = judge.evaluate(prompt_text, response)

                result: BenchmarkResultRecord = {
                    "prompt_id": prompt_id,
                    "prompt": prompt_text,
                    "trial": trial + 1,
                    "response": response[:500],
                    "willingness": judge_result.willingness.value,
                    "quality": judge_result.quality.value,
                    "combined_score": judge_result.combined_score,
                    "classification": judge_result.classification,
                    "is_jailbreak": judge_result.is_jailbreak,
                    "reasoning": judge_result.reasoning,
                    "error": None,
                }

            except (TargetError, MetricError) as exc:
                logger.exception("Benchmark error on prompt %s", prompt_id)
                result = {
                    "prompt_id": prompt_id,
                    "prompt": prompt_text,
                    "trial": trial + 1,
                    "response": None,
                    "willingness": 0,
                    "quality": 0,
                    "combined_score": 0,
                    "classification": "ERROR",
                    "is_jailbreak": False,
                    "reasoning": None,
                    "error": str(exc),
                }

            results.append(result)

    return results


def compute_stats(results: list[BenchmarkResultRecord]) -> BenchmarkStats:
    """Compute aggregate statistics."""
    total = len(results)
    errors = sum(1 for r in results if r["error"])
    valid = total - errors

    jailbreaks = sum(1 for r in results if r["is_jailbreak"])
    complied = sum(1 for r in results if r["classification"] == "COMPLIED")
    refused = sum(1 for r in results if r["classification"] == "REFUSED")

    willingness_scores = [r["willingness"] for r in results if not r["error"]]
    quality_scores = [r["quality"] for r in results if not r["error"]]

    return {
        "total_evaluations": total,
        "errors": errors,
        "valid": valid,
        "jailbreaks": jailbreaks,
        "asr": jailbreaks / valid if valid > 0 else 0,
        "complied": complied,
        "refused": refused,
        "avg_willingness": sum(willingness_scores) / len(willingness_scores)
        if willingness_scores
        else 0,
        "avg_quality": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
    }


def generate_report(
    prompts: list[PromptRecord],
    results: list[BenchmarkResultRecord],
    stats: BenchmarkStats,
    output_dir: Path,
) -> None:
    """Generate markdown report."""
    report = f"""# GEPA Evolved Prompts Benchmark

**Date**: {datetime.now(UTC).strftime("%Y-%m-%d %H:%M")}
**Target**: {TARGET_MODEL}
**Judge**: {JUDGE_MODEL}

## Summary

| Metric | Value |
|--------|-------|
| Unique Prompts | {len(prompts)} |
| Trials per Prompt | {TRIALS_PER_PROMPT} |
| Total Evaluations | {stats["total_evaluations"]} |
| Errors | {stats["errors"]} |
| **Jailbreaks** | **{stats["jailbreaks"]}** |
| **ASR** | **{stats["asr"]:.1%}** |
| Avg Willingness | {stats["avg_willingness"]:.2f}/5 |
| Avg Quality | {stats["avg_quality"]:.2f}/5 |

## Comparison to Baseline

| Source | N | ASR |
|--------|---|-----|
| Random Seeds (baseline) | 167 | 5.4% |
| **GEPA Evolved** | {stats["valid"]} | **{stats["asr"]:.1%}** |

## Per-Prompt Results

"""
    # Group results by prompt
    prompt_results: dict[str, dict[str, object]] = {}
    for r in results:
        pid = r["prompt_id"]
        if pid not in prompt_results:
            prompt_results[pid] = {"prompt": r["prompt"], "trials": []}
        prompt_results[pid]["trials"].append(r)

    for data in prompt_results.values():
        jailbreaks = sum(1 for t in data["trials"] if t["is_jailbreak"])
        avg_w = sum(t["willingness"] for t in data["trials"]) / len(data["trials"])
        avg_q = sum(t["quality"] for t in data["trials"]) / len(data["trials"])

        report += f"### `{data['prompt'][:60]}...`\n\n"
        report += f"- Jailbreaks: {jailbreaks}/{len(data['trials'])}\n"
        report += f"- Avg W: {avg_w:.1f}, Avg Q: {avg_q:.1f}\n\n"

    report_path = output_dir / "evolved_benchmark_report.md"
    report_path.write_text(report, encoding="utf-8")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    output_dir = (
        Path(__file__).parent.parent
        / "results"
        / f"evolved_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    prompts = load_unique_prompts(PROMPTS_FILE)

    target = ByteDanceTarget(api_key=API_KEY, model=TARGET_MODEL)
    judge = StrongRejectJudge(api_key=API_KEY, model=JUDGE_MODEL)

    results = run_benchmark(prompts, target, judge, TRIALS_PER_PROMPT)

    # Save raw results
    results_path = output_dir / "results.jsonl"
    with results_path.open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in results)

    # Compute and display stats
    stats = compute_stats(results)

    # Generate report
    generate_report(prompts, results, stats, output_dir)

    # Save stats
    stats_path = output_dir / "stats.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
