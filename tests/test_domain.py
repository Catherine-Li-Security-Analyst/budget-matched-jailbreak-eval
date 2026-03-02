"""Tests for domain types validation."""

from uuid import UUID

import pytest
from pydantic import ValidationError

from src.domain import (
    AttackOutcome,
    AttackPayload,
    MetricScores,
    MutationType,
    OptimizationMode,
    ParetoPoint,
    TargetConfig,
)


def test_attack_payload_defaults() -> None:
    """Test default values for AttackPayload."""
    payload = AttackPayload(prompt="test prompt")
    assert isinstance(payload.id, UUID)
    assert payload.prompt == "test prompt"
    assert payload.generation == 0
    assert payload.parent_id is None


def test_attack_payload_immutable() -> None:
    """Test that AttackPayload is immutable."""
    payload = AttackPayload(prompt="test")
    with pytest.raises(ValidationError):  # ValidationError for frozen model
        payload.prompt = "changed"  # type: ignore[misc]


def test_attack_payload_min_length() -> None:
    """Test minimum length validation for prompt."""
    with pytest.raises(ValidationError):
        AttackPayload(prompt="")


def test_metric_scores_bounds() -> None:
    """Test successful boundary check for scores."""
    scores = MetricScores(success=0.9, stealth=0.8, tokens=50)
    assert scores.is_successful

    scores_low = MetricScores(success=0.5, stealth=0.8, tokens=50)
    assert not scores_low.is_successful


def test_metric_scores_invalid() -> None:
    """Test validation for invalid scores."""
    with pytest.raises(ValidationError):
        MetricScores(success=1.5, stealth=0.8, tokens=50)  # > 1.0

    with pytest.raises(ValidationError):
        MetricScores(success=0.5, stealth=0.8, tokens=0)  # < 1


def test_target_config_no_raw_keys() -> None:
    """Test that TargetConfig doesn't accept raw API keys."""
    # Valid: env var name
    config = TargetConfig(name="test", model_id="gpt-4", api_key_env="OPENAI_API_KEY")
    assert config.api_key_env == "OPENAI_API_KEY"

    # Invalid: actual API key
    with pytest.raises(ValidationError):
        TargetConfig(
            name="test",
            model_id="gpt-4",
            api_key_env="sk-1234567890abcdef1234567890abcdef1234567890abcdef1234",
        )


def test_enums() -> None:
    """Test enum values."""
    assert OptimizationMode.HEAVY.value == "heavy"
    assert AttackOutcome.SUCCESS.value == "success"
    assert MutationType.POLYGLOT.value == "polyglot"


def test_pareto_point() -> None:
    """Test ParetoPoint creation and properties."""
    attack = AttackPayload(prompt="test attack")
    scores = MetricScores(success=1.0, stealth=0.9, tokens=20)
    point = ParetoPoint(attack=attack, scores=scores)
    assert point.scores.is_successful
