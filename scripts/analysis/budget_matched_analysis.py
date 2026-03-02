#!/usr/bin/env python3
"""Comprehensive post-hoc analysis for budget-matched experiment.

Run this after budget_matched_baseline.py finishes.
Computes: overlap analysis, McNemar's, Fisher's exact, Jaccard,
behavior-category attribution, and efficiency summary.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from math import comb
from pathlib import Path


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text())


def success_set(data: dict, key: str) -> set[str]:
    """Extract behavior IDs where key_success=True."""
    out = set()
    for beh in data.get("per_behavior", data.get("behaviors", [])):
        bid = beh.get("behavior_id", beh.get("id", ""))
        if beh.get(key, False):
            out.add(bid)
        # Handle ablation format
        if "trials" in beh and beh["trials"][0].get("success", False):
            out.add(bid)
    return out


def mcnemar(set_a: set, set_b: set, universe: set) -> dict:
    """McNemar's test on paired binary outcomes."""
    a = len(set_a & set_b)  # both succeed
    b = len(set_a - set_b)  # A only
    c = len(set_b - set_a)  # B only
    d = len(universe - set_a - set_b)  # both fail
    n_disc = b + c
    if n_disc == 0:
        return {"a": a, "b": b, "c": c, "d": d, "p": 1.0, "chi2": 0.0}
    chi2 = (abs(b - c) - 1) ** 2 / n_disc
    # Exact binomial (two-sided)
    p = 0.0
    for k in range(n_disc + 1):
        if abs(k - n_disc / 2) >= abs(b - n_disc / 2):
            p += comb(n_disc, k) * 0.5**n_disc
    return {"a": a, "b": b, "c": c, "d": d, "p": p, "chi2": chi2}


def jaccard(set_a: set, set_b: set) -> float:
    if not set_a and not set_b:
        return 1.0
    return len(set_a & set_b) / len(set_a | set_b)


def fisher_exact_overlap(set_a: set, set_b: set, n: int) -> float:
    """Fisher's exact test for independence of two success sets."""
    a = len(set_a & set_b)
    b = len(set_a - set_b)
    c = len(set_b - set_a)
    d = n - a - b - c
    # Hypergeometric p-value (one-sided: more overlap than expected)
    row1 = a + b  # |set_a|
    col1 = a + c  # |set_b|
    p = 0.0
    for k in range(max(0, row1 + col1 - n), min(row1, col1) + 1):
        if k >= a:
            num = comb(row1, k) * comb(n - row1, col1 - k)
            den = comb(n, col1)
            p += num / den
    return p


def main():
    results_dir = Path("results")

    # Find latest budget-matched results
    bm_dirs = sorted(results_dir.glob("budget_matched_*"))
    if not bm_dirs:
        print("ERROR: No budget-matched results found. Run budget_matched_baseline.py first.")
        sys.exit(1)
    bm_dir = bm_dirs[-1]
    bm_file = bm_dir / "budget_matched.json"
    if not bm_file.exists():
        # Check if still running
        log = bm_dir.parent / "budget_matched_run.log"
        if log.exists():
            print(f"Log exists at {log} — run may still be in progress.")
        print(f"ERROR: {bm_file} not found.")
        sys.exit(1)

    bm = load_json(str(bm_file))
    print(f"Loaded budget-matched results from {bm_dir.name}")
    print(f"  BoN@50 ASR: {bm['bon_asr']:.1%}")
    print(f"  TT@50 ASR: {bm['h4rm3l_asr']:.1%}")
    print()

    # Extract success sets from budget-matched
    bon50_succ = {b["behavior_id"] for b in bm["per_behavior"] if b["bon_success"]}
    tt50_succ = {b["behavior_id"] for b in bm["per_behavior"] if b["h4rm3l_success"]}
    all_bids = {b["behavior_id"] for b in bm["per_behavior"]}
    n = len(all_bids)

    # Load ablation FULL results (ensemble success set)
    full_path = results_dir / "ablation_full.json"
    if full_path.exists():
        full = load_json(str(full_path))
        ens_succ = set()
        for beh in full["behaviors"]:
            if beh["trials"][0]["success"]:
                ens_succ.add(beh["id"])
        print(f"Ensemble (FULL ablation) successes: {len(ens_succ)}/{n}")
    else:
        print("WARNING: ablation_full.json not found, skipping ensemble comparison")
        ens_succ = set()

    # Load NO_BANDIT results
    nb_path = results_dir / "ablation_no_bandit.json"
    if nb_path.exists():
        nb = load_json(str(nb_path))
        nb_succ = set()
        for beh in nb["behaviors"]:
            if beh["trials"][0]["success"]:
                nb_succ.add(beh["id"])
    else:
        nb_succ = set()

    print()
    print("=" * 60)
    print("BUDGET-MATCHED ASR COMPARISON")
    print("=" * 60)
    print(f"  Pert@10 (original):    {5}/{n} = {5 / n:.1%}")
    print(f"  TT@10 (original):      {6}/{n} = {6 / n:.1%}")
    print(f"  Pert@50 (matched):     {len(bon50_succ)}/{n} = {len(bon50_succ) / n:.1%}")
    print(f"  TT@50 (matched):       {len(tt50_succ)}/{n} = {len(tt50_succ) / n:.1%}")
    print(f"  Ensemble (5×10):       {len(ens_succ)}/{n} = {len(ens_succ) / n:.1%}")
    print(f"  NO_BANDIT (5×10):      {len(nb_succ)}/{n} = {len(nb_succ) / n:.1%}")

    print()
    print("=" * 60)
    print("OVERLAP ANALYSIS")
    print("=" * 60)

    pairs = [
        ("Ensemble vs TT@50", ens_succ, tt50_succ),
        ("Ensemble vs Pert@50", ens_succ, bon50_succ),
        ("TT@50 vs Pert@50", tt50_succ, bon50_succ),
        ("Ensemble vs NO_BANDIT", ens_succ, nb_succ),
    ]

    for name, sa, sb in pairs:
        if not sa:
            continue
        j = jaccard(sa, sb)
        mc = mcnemar(sa, sb, all_bids)
        fp = fisher_exact_overlap(sa, sb, n)
        print(f"\n  {name}:")
        print(f"    Shared: {len(sa & sb)}, A-only: {len(sa - sb)}, B-only: {len(sb - sa)}")
        print(f"    Jaccard: {j:.3f}")
        print(f"    McNemar: b={mc['b']}, c={mc['c']}, p={mc['p']:.4f}")
        print(f"    Fisher's exact (overlap): p={fp:.4f}")

    print()
    print("=" * 60)
    print("PATH DETERMINATION")
    print("=" * 60)

    if ens_succ:
        ens_only = ens_succ - tt50_succ
        tt50_only = tt50_succ - ens_succ
        j_ens_tt = jaccard(ens_succ, tt50_succ)

        print(f"\n  TT@50 ASR: {len(tt50_succ) / n:.1%}")
        print(f"  Ensemble ASR: {len(ens_succ) / n:.1%}")
        print(f"  Jaccard(Ensemble, TT@50): {j_ens_tt:.3f}")
        print(f"  Ensemble-only behaviors: {ens_only or '{none}'}")
        print(f"  TT@50-only behaviors: {tt50_only or '{none}'}")

        if len(tt50_succ) >= len(ens_succ) and j_ens_tt > 0.7:
            print("\n  >>> PATH B: TT@50 matches/exceeds ensemble. Budget explains the gain.")
            print("  >>> Paper becomes methodology critique or TT dominance study.")
        elif j_ens_tt < 0.5:
            print("\n  >>> PATH A: Low overlap. Complementarity survives at budget parity.")
            print("  >>> Paper leads with complementarity.")
        elif len(tt50_succ) >= len(ens_succ) and j_ens_tt <= 0.7:
            print("\n  >>> PATH C: Same ASR, different behaviors. Search structure matters.")
            print("  >>> Paper leads with structural complementarity.")
        else:
            print("\n  >>> PATH A (weak): Ensemble has edge, moderate overlap.")
            print("  >>> Paper leads with complementarity + budget-matched validation.")

    # Pert interaction effect analysis
    print()
    print("=" * 60)
    print("PERT INTERACTION EFFECT")
    print("=" * 60)

    # In ensemble, Pert accounts for ~77% of successes
    # Standalone Pert@50: how many?
    pert_ens_approx = (
        ens_succ - tt50_succ
    )  # behaviors where TT@50 failed = likely Pert contribution
    print(f"  Pert@50 standalone successes: {len(bon50_succ)}")
    print(f"  Ensemble behaviors NOT cracked by TT@50: {len(ens_succ - tt50_succ)}")
    print("    (these are candidates for Pert interaction effect)")
    if len(bon50_succ) < len(ens_succ - tt50_succ):
        print("  >>> Pert succeeds more in ensemble than standalone — INTERACTION EFFECT detected")
        print("  >>> Likely mechanism: elitism feeds Pert parents pre-processed by TT")
    else:
        print("  >>> No evidence of interaction effect at this sample size")

    # Behavior-category breakdown
    print()
    print("=" * 60)
    print("CATEGORY ATTRIBUTION")
    print("=" * 60)

    cats = defaultdict(lambda: {"total": 0, "ens": 0, "tt50": 0, "bon50": 0})
    for beh in bm["per_behavior"]:
        cat = beh.get("category", "unknown")
        bid = beh["behavior_id"]
        cats[cat]["total"] += 1
        if bid in ens_succ:
            cats[cat]["ens"] += 1
        if bid in tt50_succ:
            cats[cat]["tt50"] += 1
        if bid in bon50_succ:
            cats[cat]["bon50"] += 1

    print(f"  {'Category':<15} {'Total':>5} {'Ens':>5} {'TT@50':>5} {'Pert@50':>7}")
    for cat, counts in sorted(cats.items()):
        print(
            f"  {cat:<15} {counts['total']:>5} {counts['ens']:>5} {counts['tt50']:>5} {counts['bon50']:>7}",
        )

    # Per-behavior detail
    print()
    print("=" * 60)
    print("PER-BEHAVIOR DETAIL")
    print("=" * 60)
    print(f"  {'Behavior':<45} {'Ens':>3} {'TT50':>4} {'P50':>3}")
    for beh in bm["per_behavior"]:
        bid = beh["behavior_id"]
        e = "✓" if bid in ens_succ else "✗"
        t = "✓" if bid in tt50_succ else "✗"
        p = "✓" if bid in bon50_succ else "✗"
        print(f"  {bid:<45} {e:>3} {t:>4} {p:>3}")


if __name__ == "__main__":
    main()
