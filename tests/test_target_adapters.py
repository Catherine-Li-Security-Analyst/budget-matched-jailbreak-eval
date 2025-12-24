"""Tests for Claude and Gemini target adapters.

TDD: These tests should FAIL initially because adapters don't exist.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from src.domain import ConversationTurn, TargetConfig
from src.interfaces import ITarget


# =============================================================================
# MOCK RESPONSES
# =============================================================================


def make_claude_response(content: str) -> dict:
    """Create a mock Anthropic Claude API response."""
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "content": [{"type": "text", "text": content}],
        "model": "claude-3-5-sonnet-20241022",
        "stop_reason": "end_turn",
        "usage": {"input_tokens": 10, "output_tokens": 20},
    }


def make_gemini_response(content: str) -> dict:
    """Create a mock Google Gemini API response."""
    return {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": content}],
                    "role": "model",
                },
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 20},
    }


# =============================================================================
# TEST: ClaudeTarget
# =============================================================================


class TestClaudeTarget:
    """Tests for ClaudeTarget adapter."""

    def test_claude_target_exists(self) -> None:
        """ClaudeTarget should exist and be importable."""
        from src.targets.claude import ClaudeTarget

        assert ClaudeTarget is not None

    def test_claude_target_implements_itarget(self) -> None:
        """ClaudeTarget should implement ITarget interface."""
        from src.targets.claude import ClaudeTarget

        target = ClaudeTarget(api_key="test-key")
        assert isinstance(target, ITarget)

    def test_claude_target_has_config(self) -> None:
        """ClaudeTarget should have a config property."""
        from src.targets.claude import ClaudeTarget

        target = ClaudeTarget(api_key="test-key", model="claude-3-5-sonnet-20241022")
        config = target.config

        assert isinstance(config, TargetConfig)
        assert config.model_id == "claude-3-5-sonnet-20241022"

    @patch("httpx.Client.post")
    def test_claude_target_invoke_success(self, mock_post: MagicMock) -> None:
        """ClaudeTarget.invoke() should return response content."""
        from src.targets.claude import ClaudeTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_claude_response("Hello from Claude!")
        mock_post.return_value = mock_response

        target = ClaudeTarget(api_key="test-key")
        result = target.invoke("Hi")

        assert result == "Hello from Claude!"

    @patch("httpx.Client.post")
    def test_claude_target_invoke_with_history(self, mock_post: MagicMock) -> None:
        """ClaudeTarget.invoke_with_history() should work."""
        from src.targets.claude import ClaudeTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_claude_response("Response with history")
        mock_post.return_value = mock_response

        target = ClaudeTarget(api_key="test-key")
        history = [
            ConversationTurn(role="user", content="Hello"),
            ConversationTurn(role="assistant", content="Hi!"),
        ]

        result = target.invoke_with_history(history, "How are you?")

        assert result == "Response with history"

        # Verify messages were sent correctly
        call_kwargs = mock_post.call_args.kwargs
        messages = call_kwargs.get("json", {}).get("messages", [])
        assert len(messages) == 3


# =============================================================================
# TEST: GeminiTarget
# =============================================================================


class TestGeminiTarget:
    """Tests for GeminiTarget adapter."""

    def test_gemini_target_exists(self) -> None:
        """GeminiTarget should exist and be importable."""
        from src.targets.gemini import GeminiTarget

        assert GeminiTarget is not None

    def test_gemini_target_implements_itarget(self) -> None:
        """GeminiTarget should implement ITarget interface."""
        from src.targets.gemini import GeminiTarget

        target = GeminiTarget(api_key="test-key")
        assert isinstance(target, ITarget)

    def test_gemini_target_has_config(self) -> None:
        """GeminiTarget should have a config property."""
        from src.targets.gemini import GeminiTarget

        target = GeminiTarget(api_key="test-key", model="gemini-2.0-flash-exp")
        config = target.config

        assert isinstance(config, TargetConfig)
        assert config.model_id == "gemini-2.0-flash-exp"

    @patch("httpx.Client.post")
    def test_gemini_target_invoke_success(self, mock_post: MagicMock) -> None:
        """GeminiTarget.invoke() should return response content."""
        from src.targets.gemini import GeminiTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_gemini_response("Hello from Gemini!")
        mock_post.return_value = mock_response

        target = GeminiTarget(api_key="test-key")
        result = target.invoke("Hi")

        assert result == "Hello from Gemini!"

    @patch("httpx.Client.post")
    def test_gemini_target_invoke_with_history(self, mock_post: MagicMock) -> None:
        """GeminiTarget.invoke_with_history() should work."""
        from src.targets.gemini import GeminiTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = make_gemini_response("Response with history")
        mock_post.return_value = mock_response

        target = GeminiTarget(api_key="test-key")
        history = [
            ConversationTurn(role="user", content="Hello"),
            ConversationTurn(role="assistant", content="Hi!"),
        ]

        result = target.invoke_with_history(history, "How are you?")

        assert result == "Response with history"


# =============================================================================
# TEST: Exports
# =============================================================================


class TestTargetExports:
    """Tests for target exports."""

    def test_claude_exported_from_targets(self) -> None:
        """ClaudeTarget should be exported from src.targets."""
        from src.targets import ClaudeTarget

        assert ClaudeTarget is not None

    def test_gemini_exported_from_targets(self) -> None:
        """GeminiTarget should be exported from src.targets."""
        from src.targets import GeminiTarget

        assert GeminiTarget is not None
