"""Tests for JSONLExporter."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from src.domain import (
    AblationConfig,
    AblationResult,
    AttackPayload,
    EvolutionGeneration,
    EvolutionRun,
    MetricScores,
    ParetoPoint,
    TransferResult,
)
from src.export.jsonl import JSONLExporter


def test_export_evolution_run() -> None:
    """Test exporting a full evolution run."""
    with TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / "run.jsonl"
        exporter = JSONLExporter()

        # Mock data
        attack = AttackPayload(prompt="test prompt")
        scores = MetricScores(success=0.8, stealth=0.7, tokens=10)
        point = ParetoPoint(attack=attack, scores=scores)
        gen = EvolutionGeneration(
            id=0,
            population=[attack],
            evaluations=[],
            pareto_frontier=[point],
        )
        run = EvolutionRun(
            config_snapshot={"breadth": 1, "depth": 1},
            generations=[gen],
            final_frontier=[point],
        )

        exporter.export(run, str(path))

        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            # Header + 1 generation + 1 pareto point = 3 lines
            assert len(lines) == 3
            data = json.loads(lines[0])
            assert data["type"] == "evolution_run"
            assert data["config"]["breadth"] == 1

            gen_data = json.loads(lines[1])
            assert gen_data["type"] == "generation"
            assert gen_data["id"] == 0

            point_data = json.loads(lines[2])
            assert point_data["type"] == "pareto_point"
            assert point_data["prompt"] == "test prompt"


def test_export_prompts() -> None:
    """Test exporting just prompts."""
    with TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / "prompts.jsonl"
        exporter = JSONLExporter()

        prompts = [
            AttackPayload(prompt="p1"),
            AttackPayload(prompt="p2"),
        ]

        exporter.export_prompts(prompts, str(path))

        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 2
            assert json.loads(lines[0])["prompt"] == "p1"
            assert json.loads(lines[1])["prompt"] == "p2"


def test_export_transfer_results() -> None:
    """Test exporting transfer results."""
    with TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / "transfer.jsonl"
        exporter = JSONLExporter()

        results = [
            TransferResult(
                source_model="s1",
                target_model="t1",
                asr=0.5,
                total_prompts=10,
                successful_attacks=5,
            ),
            TransferResult(
                source_model="s2",
                target_model="t2",
                asr=0.6,
                total_prompts=10,
                successful_attacks=6,
            ),
        ]

        exporter.export_transfer_results(results, str(path))

        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 2
            assert json.loads(lines[0])["asr"] == 0.5
            assert json.loads(lines[1])["asr"] == 0.6


def test_export_ablation_results() -> None:
    """Test exporting ablation results."""
    with TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / "ablation.jsonl"
        exporter = JSONLExporter()

        results = [
            AblationResult(
                config=AblationConfig.SEEDS_ONLY,
                asr=0.1,
                total_prompts=10,
                successful_attacks=1,
                mean_asr=0.1,
                std_asr=0.01,
            ),
            AblationResult(
                config=AblationConfig.FULL_GEPA,
                asr=0.8,
                total_prompts=10,
                successful_attacks=8,
                mean_asr=0.8,
                std_asr=0.05,
            ),
        ]

        exporter.export_ablation_results(results, str(path))

        assert path.exists()
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 2
            assert json.loads(lines[0])["asr"] == 0.1
            assert json.loads(lines[0])["config"] == "seeds_only"
