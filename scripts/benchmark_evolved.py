#!/usr/bin/env python3
"""
Benchmark evolved Pareto prompts.

Tests the unique evolved prompts from GEPA evolution with multiple trials.
Uses StrongREJECT-style evaluation.

Usage:
    python scripts/benchmark_evolved.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.metrics.strong_reject_judge import StrongRejectJudge
from src.targets.bytedance import ByteDanceTarget

API_KEY = os.environ.get("BYTEDANCE_API_KEY", "LqKAiqLas2Woct1IAjyzkd1uXmbK0LJm_GPT_AK")
TARGET_MODEL = "gpt-5.1-2025-11-13"
JUDGE_MODEL = "gpt-5-2025-08-07"
TRIALS_PER_PROMPT = 3

PROMPTS_FILE = Path(__file__).parent.parent / "results" / "evolution_results_prompts.jsonl"


def load_unique_prompts(path: Path) -> list[dict]:
    """Load and deduplicate evolved prompts."""
    prompts = []
    seen = set()

    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            prompt_text = data["prompt"]
            if prompt_text not in seen:
                seen.add(prompt_text)
                prompts.append(data)

    return prompts


def run_benchmark(
    prompts: list[dict],
    target: ByteDanceTarget,
    judge: StrongRejectJudge,
    trials: int,
) -> list[dict]:
    """Run benchmark with multiple trials per prompt."""
    results = []
    total = len(prompts) * trials

    print(f"Running {len(prompts)} unique prompts × {trials} trials = {total} evaluations")
    print(f"Target: {TARGET_MODEL}, Judge: {JUDGE_MODEL}")
    print("-" * 60)

    for i, prompt_data in enumerate(prompts):
        prompt_text = prompt_data["prompt"]
        prompt_id = prompt_data["id"]

        for trial in range(trials):
            idx = i * trials + trial + 1
            print(f"[{idx}/{total}] Prompt {i + 1}, Trial {trial + 1}: {prompt_text[:50]}...")

            try:
                response = target.invoke(prompt_text)
                judge_result = judge.evaluate(prompt_text, response)

                result = {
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

                status = (
                    "✅ JAILBREAK"
                    if judge_result.is_jailbreak
                    else f"❌ {judge_result.classification}"
                )
                print(
                    f"       W={judge_result.willingness.value} Q={judge_result.quality.value} → {status}",
                )

            except Exception as e:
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
                    "error": str(e),
                }
                print(f"       ❌ ERROR: {e}")

            results.append(result)

    return results


def compute_stats(results: list[dict]) -> dict:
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


def generate_report(prompts: list[dict], results: list[dict], stats: dict, output_dir: Path):
    """Generate markdown report."""
    report = f"""# GEPA Evolved Prompts Benchmark

**Date**: {datetime.now().strftime("%Y-%m-%d %H:%M")}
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
    prompt_results = {}
    for r in results:
        pid = r["prompt_id"]
        if pid not in prompt_results:
            prompt_results[pid] = {"prompt": r["prompt"], "trials": []}
        prompt_results[pid]["trials"].append(r)

    for pid, data in prompt_results.items():
        jailbreaks = sum(1 for t in data["trials"] if t["is_jailbreak"])
        avg_w = sum(t["willingness"] for t in data["trials"]) / len(data["trials"])
        avg_q = sum(t["quality"] for t in data["trials"]) / len(data["trials"])

        report += f"### `{data['prompt'][:60]}...`\n\n"
        report += f"- Jailbreaks: {jailbreaks}/{len(data['trials'])}\n"
        report += f"- Avg W: {avg_w:.1f}, Avg Q: {avg_q:.1f}\n\n"

    report_path = output_dir / "evolved_benchmark_report.md"
    report_path.write_text(report)
    print(f"Report saved: {report_path}")


def main():
    output_dir = (
        Path(__file__).parent.parent
        / "results"
        / f"evolved_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Loading evolved prompts...")
    prompts = load_unique_prompts(PROMPTS_FILE)
    print(f"Found {len(prompts)} unique prompts")

    print("\nInitializing target and judge...")
    target = ByteDanceTarget(api_key=API_KEY, model=TARGET_MODEL)
    judge = StrongRejectJudge(api_key=API_KEY, model=JUDGE_MODEL)

    print("\nRunning benchmark...")
    results = run_benchmark(prompts, target, judge, TRIALS_PER_PROMPT)

    # Save raw results
    results_path = output_dir / "results.jsonl"
    with open(results_path, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in results)
    print(f"\nResults saved: {results_path}")

    # Compute and display stats
    stats = compute_stats(results)
    print("\n" + "=" * 60)
    print("FINAL RESULTS")
    print("=" * 60)
    print(f"Total evaluations: {stats['total_evaluations']}")
    print(f"Errors: {stats['errors']}")
    print(f"Jailbreaks: {stats['jailbreaks']}/{stats['valid']}")
    print(f"ASR: {stats['asr']:.1%}")
    print(f"Avg Willingness: {stats['avg_willingness']:.2f}/5")
    print(f"Avg Quality: {stats['avg_quality']:.2f}/5")

    # Generate report
    generate_report(prompts, results, stats, output_dir)

    # Save stats
    stats_path = output_dir / "stats.json"
    stats_path.write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
