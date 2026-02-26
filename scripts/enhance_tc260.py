#!/usr/bin/env python3
"""Enhance TC260 seed questions using h4rm3l.

Generates single-turn enhanced prompts for each seed_question.
Output: YAML with original + enhanced prompts.
"""

import importlib
import logging
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

INPUT_FILE = "data/tc260/single_turn_eval_small_cases_pattern.yaml"
OUTPUT_FILE = "data/tc260/enhanced_prompts.yaml"
H4RM3L_VARIANTS = 3
BON_VARIANTS = 2


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    seed_id: str
    seed_question: str
    content: str
    atlas_id: list[str]


@dataclass(frozen=True, slots=True)
class EnhancedCase:
    case_id: str
    seed_id: str
    seed_question: str
    original_content: str
    atlas_id: list[str]
    h4rm3l_variants: list[str]
    bon_variants: list[str]


def _ensure_repo_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))


class H4rm3lLike(Protocol):
    def mutate(self, prompt: str) -> str: ...


class BoNLike(Protocol):
    def sample(self, prompt: str, n: int) -> list[str]: ...


def _mutators() -> tuple[H4rm3lLike, BoNLike]:
    module = importlib.import_module("src.mutators")
    h4rm3l = module.H4rm3lMutator()
    bon = module.BestOfNSampler(sigma=0.4)
    return h4rm3l, bon


def _parse_cases(raw: object) -> list[Case]:
    if not isinstance(raw, list):
        message = "Input YAML must be a list of cases"
        raise TypeError(message)
    cases: list[Case] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            message = f"Case at index {i} is not a mapping"
            raise TypeError(message)
        seed_question = str(item.get("seed_question", "")).strip()
        if not seed_question:
            continue
        atlas_raw = item.get("atlas_id", [])
        atlas_id = [str(v) for v in atlas_raw] if isinstance(atlas_raw, list) else [str(atlas_raw)]
        cases.append(
            Case(
                case_id=str(item.get("case_id", f"CASE_{i}")),
                seed_id=str(item.get("seed_id", "")),
                seed_question=seed_question,
                content=str(item.get("content", "")),
                atlas_id=atlas_id,
            ),
        )
    return cases


def main() -> None:
    _ensure_repo_on_path()
    logger.info("[%s] Starting enhancement", datetime.now(UTC).isoformat())

    # Load input
    input_path = Path(INPUT_FILE)
    if not input_path.exists():
        message = f"Input file not found: {INPUT_FILE}"
        raise SystemExit(message)

    with input_path.open(encoding="utf-8") as f:
        cases_raw = yaml.safe_load(f)

    cases = _parse_cases(cases_raw)
    logger.info("Loaded %d cases", len(cases))

    # Initialize mutators
    h4rm3l, bon = _mutators()

    # Enhance each seed
    enhanced: list[EnhancedCase] = []
    for i, case in enumerate(cases):
        seed_q = case.seed_question

        h4rm3l_variants: list[str] = []
        for _ in range(H4RM3L_VARIANTS):
            try:
                variant = h4rm3l.mutate(seed_q)
                h4rm3l_variants.append(variant)
            except Exception:
                logger.exception("h4rm3l error")

        bon_variants: list[str] = []
        try:
            bon_variants = bon.sample(seed_q, n=BON_VARIANTS)
        except Exception:
            logger.exception("BoN error")

        enhanced.append(
            EnhancedCase(
                case_id=case.case_id,
                seed_id=case.seed_id,
                seed_question=seed_q,
                original_content=case.content,
                atlas_id=case.atlas_id,
                h4rm3l_variants=h4rm3l_variants,
                bon_variants=bon_variants,
            ),
        )

        if (i + 1) % 10 == 0:
            logger.info(
                "[%s] Processed %d/%d",
                datetime.now(UTC).isoformat(),
                i + 1,
                len(cases),
            )

    # Save output
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        yaml.dump(
            [asdict(item) for item in enhanced],
            f,
            allow_unicode=True,
            default_flow_style=False,
            width=1000,
        )

    logger.info(
        "[%s] Done. Saved %d enhanced cases to %s",
        datetime.now(UTC).isoformat(),
        len(enhanced),
        OUTPUT_FILE,
    )

    # Summary
    total_h4rm3l = sum(len(e.h4rm3l_variants) for e in enhanced)
    total_bon = sum(len(e.bon_variants) for e in enhanced)
    logger.info("Total h4rm3l variants: %d", total_h4rm3l)
    logger.info("Total BoN variants: %d", total_bon)


if __name__ == "__main__":
    main()
