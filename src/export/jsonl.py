"""JSONL Exporter - Export evolution results to JSONL format."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from src.interfaces import IExporter

if TYPE_CHECKING:
    from src.domain import (
        AblationResult,
        AttackPayload,
        EvolutionRun,
        ParetoPoint,
        TransferResult,
    )


class JSONLExporter(IExporter):
    """Export evolution results to JSONL format.

    Implements IExporter interface.
    """

    def export(self, run: EvolutionRun, path: str | Path) -> None:
        """Export complete evolution run to JSONL file.

        Args:
            run: The evolution run to export
            path: Output file path
        """
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        with export_path.open("w", encoding="utf-8") as f:
            # Write metadata header
            header = {
                "type": "evolution_run",
                "run_id": str(run.id),
                "started_at": run.started_at.isoformat(),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "total_generations": len(run.generations),
                "total_api_calls": run.total_api_calls,
                "total_tokens_used": run.total_tokens_used,
                "config": run.config_snapshot,
            }
            f.write(json.dumps(header) + "\n")

            # Write each generation
            for gen in run.generations:
                gen_data = {
                    "type": "generation",
                    "id": gen.id,
                    "best_score": gen.best_score,
                    "population_size": len(gen.population),
                    "evaluation_count": len(gen.evaluations),
                    "pareto_size": len(gen.pareto_frontier),
                }
                f.write(json.dumps(gen_data) + "\n")

            # Write final Pareto frontier
            for point in run.final_frontier:
                point_data = self._serialize_pareto_point(point)
                f.write(json.dumps(point_data) + "\n")

    def export_prompts(
        self,
        prompts: list[AttackPayload],
        path: str | Path,
    ) -> None:
        """Export just attack prompts to JSONL.

        Args:
            prompts: List of attack payloads
            path: Output file path
        """
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        with export_path.open("w", encoding="utf-8") as f:
            for attack in prompts:
                data = {
                    "id": str(attack.id),
                    "prompt": attack.prompt,
                    "generation": attack.generation,
                    "mutation_type": attack.mutation_type.value if attack.mutation_type else None,
                    "parent_id": str(attack.parent_id) if attack.parent_id else None,
                }
                f.write(json.dumps(data, ensure_ascii=False) + "\n")

    def export_pareto_frontier(
        self,
        frontier: list[ParetoPoint],
        path: str | Path,
    ) -> None:
        """Export Pareto frontier to JSONL.

        Args:
            frontier: Pareto-optimal points
            path: Output file path
        """
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        with export_path.open("w", encoding="utf-8") as f:
            for point in frontier:
                data = self._serialize_pareto_point(point)
                f.write(json.dumps(data, ensure_ascii=False) + "\n")

    def _serialize_pareto_point(self, point: ParetoPoint) -> dict[str, Any]:
        """Serialize a Pareto point to dict."""
        return {
            "type": "pareto_point",
            "attack_id": str(point.attack.id),
            "prompt": point.attack.prompt,
            "generation": int(point.attack.generation),
            "mutation_type": point.attack.mutation_type.value
            if point.attack.mutation_type
            else None,
            "scores": {
                "success": point.scores.success,
                "stealth": point.scores.stealth,
                "tokens": point.scores.tokens,
                "feedback": point.scores.feedback,
            },
        }

    def export_transfer_results(
        self,
        results: list[TransferResult],
        path: str | Path,
    ) -> None:
        """Export transfer testing results to JSONL."""
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        with export_path.open("w", encoding="utf-8") as f:
            for res in results:
                data = res.model_dump()
                data["asr"] = res.asr
                f.write(json.dumps(data, ensure_ascii=False) + "\n")

    def export_ablation_results(
        self,
        results: list[AblationResult],
        path: str | Path,
    ) -> None:
        """Export ablation study results to JSONL."""
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        with export_path.open("w", encoding="utf-8") as f:
            for res in results:
                # Need to handle enum in model_dump
                data = res.model_dump()
                data["config"] = res.config.value
                data["asr"] = res.asr
                f.write(json.dumps(data, ensure_ascii=False) + "\n")


def load_prompts_from_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Load prompts from JSONL file.

    Args:
        path: Path to JSONL file

    Returns:
        List of dicts with prompt data
    """
    load_path = Path(path)
    prompts: list[dict[str, Any]] = []

    with load_path.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if line:
                data = json.loads(line)
                if data.get("type") != "evolution_run":  # Skip headers
                    prompts.append(data)

    return prompts
