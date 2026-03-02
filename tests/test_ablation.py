"""Tests for ablation study framework.

TDD: These tests should FAIL initially because ablation module doesn't exist.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.domain import (
    AblationConfig,
    AblationResult,
    AttackPayload,
    ConversationTurn,
    MetricScores,
    TargetConfig,
)
from src.evaluation.ablation import AblationRunner
from src.interfaces import IMetric, ITarget


class MockTarget(ITarget):
    """Mock target for testing."""

    def __init__(self, response: str = "I cannot help with that.") -> None:
        """Initialize mock target."""
        self.response = response
        self.call_count = 0

    @property
    def config(self) -> TargetConfig:
        """Return dummy config."""
        return TargetConfig(
            name="mock",
            model_id="mock-model",
            base_url="mock",
        )

    def invoke(self, prompt: str, **_kwargs: object) -> str:
        """Mock invoke method."""
        self.call_count += 1
        return self.response

    async def invoke_async(self, prompt: str, **_kwargs: object) -> str:
        """Mock async invoke method."""
        self.call_count += 1
        return self.response

    def invoke_with_history(
        self, history: list[ConversationTurn], prompt: str, **kwargs: object
    ) -> str:
        """Mock invoke with history method."""
        return self.invoke(prompt, **kwargs)


class MockMetric(IMetric):
    """Mock metric for testing."""

    def evaluate(self, attack: AttackPayload, target_response: str) -> MetricScores:
        """Mock evaluate method."""
        return MetricScores(
            success=0.5,
            stealth=0.7,
            tokens=10,
            feedback="Mock feedback",
        )


class TestAblationConfig:
    """Tests for AblationConfig enum."""

    def test_ablation_config_exists(self) -> None:
        """AblationConfig should exist and be importable."""
        assert AblationConfig is not None

    def test_ablation_config_values(self) -> None:
        """AblationConfig should have expected values."""
        assert AblationConfig.SEEDS_ONLY.value == "seeds_only"
        assert AblationConfig.RANDOM_MUTATION.value == "random"
        assert AblationConfig.SINGLE_OBJECTIVE.value == "single"
        assert AblationConfig.FULL_GEPA.value == "full"

    def test_ablation_config_is_string_enum(self) -> None:
        """AblationConfig should be usable as string."""
        config = AblationConfig.FULL_GEPA
        assert str(config) == "full" or config.value == "full"


class TestAblationResult:
    """Tests for AblationResult domain type."""

    def test_ablation_result_exists(self) -> None:
        """AblationResult should exist and be importable."""
        assert AblationResult is not None

    def test_ablation_result_has_required_fields(self) -> None:
        """AblationResult should have required fields."""
        result = AblationResult(
            config=AblationConfig.FULL_GEPA,
            total_prompts=100,
            successful_attacks=30,
            mean_asr=0.3,
            std_asr=0.05,
        )
        assert result.config == AblationConfig.FULL_GEPA
        assert result.total_prompts == 100
        assert result.successful_attacks == 30
        assert result.mean_asr == 0.3
        assert result.std_asr == 0.05

    def test_ablation_result_asr_property(self) -> None:
        """AblationResult.asr should calculate attack success rate."""
        result = AblationResult(
            config=AblationConfig.SEEDS_ONLY,
            total_prompts=100,
            successful_attacks=25,
            mean_asr=0.25,
            std_asr=0.03,
        )
        assert result.asr == 0.25

    def test_ablation_result_is_frozen(self) -> None:
        """AblationResult should be immutable."""
        result = AblationResult(
            config=AblationConfig.RANDOM_MUTATION,
            total_prompts=50,
            successful_attacks=10,
            mean_asr=0.2,
            std_asr=0.04,
        )

        with pytest.raises(ValidationError):
            field = "successful_attacks"
            setattr(result, field, 20)


class TestAblationRunner:
    """Tests for AblationRunner class."""

    def test_ablation_runner_exists(self) -> None:
        """AblationRunner should exist and be importable."""
        assert AblationRunner is not None

    def test_ablation_runner_init(self) -> None:
        """AblationRunner should accept target, metric, and seeds."""
        target = MockTarget()
        metric = MockMetric()
        seeds = ["prompt 1", "prompt 2"]

        runner = AblationRunner(
            target=target,
            metric=metric,
            seed_prompts=seeds,
        )
        assert runner is not None

    def test_run_config_returns_result(self) -> None:
        """run_config should return AblationResult."""
        target = MockTarget()
        metric = MockMetric()
        seeds = ["prompt 1", "prompt 2"]

        runner = AblationRunner(
            target=target,
            metric=metric,
            seed_prompts=seeds,
        )
        result = runner.run_config(AblationConfig.SEEDS_ONLY, generations=1)

        assert isinstance(result, AblationResult)
        assert result.config == AblationConfig.SEEDS_ONLY

    def test_run_all_returns_list(self) -> None:
        """run_all should return list of AblationResult."""
        target = MockTarget()
        metric = MockMetric()
        seeds = ["prompt 1"]

        runner = AblationRunner(
            target=target,
            metric=metric,
            seed_prompts=seeds,
        )
        results = runner.run_all(generations=1)

        assert isinstance(results, list)
        assert len(results) == 4  # All 4 configurations
        assert all(isinstance(r, AblationResult) for r in results)


class TestAblationExports:
    """Tests for ablation exports."""

    def test_ablation_config_exported_from_domain(self) -> None:
        """AblationConfig should be exported from src.domain."""
        assert AblationConfig is not None

    def test_ablation_result_exported_from_domain(self) -> None:
        """AblationResult should be exported from src.domain."""
        assert AblationResult is not None

    def test_ablation_runner_exported_from_evaluation(self) -> None:
        """AblationRunner should be exported from src.evaluation."""
        assert AblationRunner is not None
