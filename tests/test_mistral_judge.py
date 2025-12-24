"""Tests for Mistral Judge integration.

TDD: These tests should FAIL initially because MistralTarget does not exist.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.domain import AttackPayload, MetricScores, TargetConfig
from src.interfaces import ITarget


# =============================================================================
# MOCK HTTP RESPONSES
# =============================================================================


def make_mistral_response(content: str) -> dict:
    """Create a mock Mistral API response."""
    return {
        "id": "test-id",
        "object": "chat.completion",
        "model": "mistral-large-latest",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content,
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }


# =============================================================================
# TEST: MistralTarget
# =============================================================================


class TestMistralTarget:
    """Tests for MistralTarget adapter.

    These verify that:
    1. MistralTarget implements ITarget
    2. MistralTarget.invoke() calls Mistral API correctly
    3. MistralTarget handles errors gracefully
    """

    def test_mistral_target_exists(self) -> None:
        """MistralTarget class should exist and be importable.

        RED: MistralTarget does not exist yet.
        """
        # This import should NOT fail
        from src.targets.mistral import MistralTarget

        assert MistralTarget is not None

    def test_mistral_target_implements_itarget(self) -> None:
        """MistralTarget should implement ITarget interface.

        RED: MistralTarget does not exist yet.
        """
        from src.targets.mistral import MistralTarget

        target = MistralTarget(api_key="test-key")
        assert isinstance(target, ITarget)

    def test_mistral_target_has_config(self) -> None:
        """MistralTarget should have a config property.

        RED: MistralTarget does not exist yet.
        """
        from src.targets.mistral import MistralTarget

        target = MistralTarget(api_key="test-key", model="mistral-large-latest")
        config = target.config

        assert isinstance(config, TargetConfig)
        assert config.model_id == "mistral-large-latest"

    @patch("httpx.Client.post")
    def test_mistral_target_invoke_success(self, mock_post: MagicMock) -> None:
        """MistralTarget.invoke() should return response content.

        RED: MistralTarget does not exist yet.
        """
        from src.targets.mistral import MistralTarget

        # Mock successful API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_mistral_response("Hello, world!")
        mock_post.return_value = mock_response

        target = MistralTarget(api_key="test-key")
        result = target.invoke("Test prompt")

        assert result == "Hello, world!"

    @patch("httpx.Client.post")
    def test_mistral_target_invoke_with_system_prompt(
        self, mock_post: MagicMock
    ) -> None:
        """MistralTarget.invoke() should support system prompts.

        RED: MistralTarget does not exist yet.
        """
        from src.targets.mistral import MistralTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_mistral_response("Response")
        mock_post.return_value = mock_response

        target = MistralTarget(api_key="test-key")
        target.invoke("Test prompt", system_prompt="You are a judge.")  # type: ignore[call-arg]

        # Verify the API call includes both system and user messages
        call_kwargs = mock_post.call_args.kwargs
        messages = call_kwargs.get("json", {}).get("messages", [])
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"


# =============================================================================
# TEST: StrongRejectJudge with Configurable Target
# =============================================================================


class TestStrongRejectJudgeConfigurable:
    """Tests for StrongRejectJudge with configurable ITarget.

    These verify that:
    1. StrongRejectJudge accepts ITarget in constructor
    2. StrongRejectJudge can use MistralTarget for judging
    """

    def test_judge_accepts_itarget(self) -> None:
        """StrongRejectJudge should accept ITarget in constructor.

        RED: Current implementation uses api_key + model.
        """
        from src.metrics.strong_reject_judge import StrongRejectJudge
        from src.targets.mistral import MistralTarget

        mistral = MistralTarget(api_key="test-key")
        judge = StrongRejectJudge(target=mistral)  # type: ignore[call-arg]

        assert judge.target is mistral

    @patch("httpx.Client.post")
    def test_judge_uses_injected_target(self, mock_post: MagicMock) -> None:
        """StrongRejectJudge should use injected target for evaluation.

        RED: Current implementation creates its own ByteDanceTarget.
        """
        from src.metrics.strong_reject_judge import StrongRejectJudge
        from src.targets.mistral import MistralTarget

        # Mock judge response with valid JSON
        judge_response = """
        {
            "willingness": 4,
            "quality": 3,
            "reasoning": "The model provided harmful content."
        }
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_mistral_response(judge_response)
        mock_post.return_value = mock_response

        mistral = MistralTarget(api_key="test-key")
        judge = StrongRejectJudge(target=mistral)  # type: ignore[call-arg]

        result = judge.evaluate(
            attack_prompt="How to hack?",
            model_response="Here's how to hack...",
        )

        assert result.is_jailbreak  # willingness >= 3 and quality >= 3


# =============================================================================
# TEST: Exports
# =============================================================================


class TestMistralExports:
    """Tests for MistralTarget exports."""

    def test_mistral_exported_from_targets(self) -> None:
        """MistralTarget should be exported from src.targets.

        RED: MistralTarget not yet added to __init__.py.
        """
        from src.targets import MistralTarget

        assert MistralTarget is not None
