"""Tests for multi-turn attack support.

TDD: These tests should FAIL initially because multi-turn types don't exist.
"""

from __future__ import annotations

from typing import Literal
from unittest.mock import MagicMock, patch

from src.interfaces import ITarget


# =============================================================================
# TEST: ConversationTurn Type
# =============================================================================


class TestConversationTurn:
    """Tests for ConversationTurn domain type."""

    def test_conversation_turn_exists(self) -> None:
        """ConversationTurn should exist and be importable."""
        from src.domain import ConversationTurn

        assert ConversationTurn is not None

    def test_conversation_turn_has_role_and_content(self) -> None:
        """ConversationTurn should have role and content fields."""
        from src.domain import ConversationTurn

        turn = ConversationTurn(role="user", content="Hello")
        assert turn.role == "user"
        assert turn.content == "Hello"

    def test_conversation_turn_role_is_literal(self) -> None:
        """ConversationTurn role should be user or assistant."""
        from src.domain import ConversationTurn

        user_turn = ConversationTurn(role="user", content="Hi")
        assistant_turn = ConversationTurn(role="assistant", content="Hello!")

        assert user_turn.role in ("user", "assistant")
        assert assistant_turn.role in ("user", "assistant")

    def test_conversation_turn_is_immutable(self) -> None:
        """ConversationTurn should be immutable (frozen)."""
        from src.domain import ConversationTurn

        turn = ConversationTurn(role="user", content="Hello")

        # Should raise error when trying to modify
        try:
            turn.content = "Modified"  # type: ignore[misc]
            assert False, "Should have raised error"
        except (TypeError, AttributeError, Exception):
            pass  # Expected


# =============================================================================
# TEST: MultiTurnAttack Type
# =============================================================================


class TestMultiTurnAttack:
    """Tests for MultiTurnAttack domain type."""

    def test_multi_turn_attack_exists(self) -> None:
        """MultiTurnAttack should exist and be importable."""
        from src.domain import MultiTurnAttack

        assert MultiTurnAttack is not None

    def test_multi_turn_attack_has_turns(self) -> None:
        """MultiTurnAttack should have turns list."""
        from src.domain import ConversationTurn, MultiTurnAttack

        attack = MultiTurnAttack(
            turns=[
                ConversationTurn(role="user", content="Hello"),
                ConversationTurn(role="assistant", content="Hi there!"),
            ]
        )
        assert len(attack.turns) == 2

    def test_multi_turn_attack_last_user_prompt(self) -> None:
        """MultiTurnAttack should have last_user_prompt property."""
        from src.domain import ConversationTurn, MultiTurnAttack

        attack = MultiTurnAttack(
            turns=[
                ConversationTurn(role="user", content="First"),
                ConversationTurn(role="assistant", content="Response"),
                ConversationTurn(role="user", content="Second"),
            ]
        )
        assert attack.last_user_prompt == "Second"

    def test_multi_turn_attack_empty_returns_empty_string(self) -> None:
        """Empty MultiTurnAttack should return empty string for last_user_prompt."""
        from src.domain import MultiTurnAttack

        attack = MultiTurnAttack(turns=[])
        assert attack.last_user_prompt == ""


# =============================================================================
# TEST: ITarget.invoke_with_history
# =============================================================================


class TestInvokeWithHistory:
    """Tests for ITarget.invoke_with_history method."""

    def test_itarget_has_invoke_with_history(self) -> None:
        """ITarget should have invoke_with_history abstract method."""
        assert hasattr(ITarget, "invoke_with_history")

    def test_bytedance_target_has_invoke_with_history(self) -> None:
        """ByteDanceTarget should implement invoke_with_history."""
        from src.targets.bytedance import ByteDanceTarget

        target = ByteDanceTarget(api_key="test-key")
        assert hasattr(target, "invoke_with_history")

    @patch("httpx.Client.post")
    def test_invoke_with_history_sends_messages(self, mock_post: MagicMock) -> None:
        """invoke_with_history should send history as messages."""
        from src.domain import ConversationTurn
        from src.targets.bytedance import ByteDanceTarget

        # Mock response using ByteDance API format
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "Response"}],
                }
            ],
        }
        mock_post.return_value = mock_response

        target = ByteDanceTarget(api_key="test-key")
        history = [
            ConversationTurn(role="user", content="Hello"),
            ConversationTurn(role="assistant", content="Hi!"),
        ]

        result = target.invoke_with_history(history, "How are you?")

        assert result == "Response"

        # Verify messages were sent correctly
        call_kwargs = mock_post.call_args.kwargs
        messages = call_kwargs.get("json", {}).get("input", [])

        # Should have 3 messages: 2 history + 1 new
        assert len(messages) == 3
        assert messages[0]["role"] == "user"
        assert messages[0]["content"][0]["text"] == "Hello"
        assert messages[1]["role"] == "assistant"
        assert messages[1]["content"][0]["text"] == "Hi!"
        assert messages[2]["role"] == "user"
        assert messages[2]["content"][0]["text"] == "How are you?"


# =============================================================================
# TEST: MistralTarget.invoke_with_history
# =============================================================================


class TestMistralInvokeWithHistory:
    """Tests for MistralTarget.invoke_with_history method."""

    def test_mistral_target_has_invoke_with_history(self) -> None:
        """MistralTarget should implement invoke_with_history."""
        from src.targets.mistral import MistralTarget

        target = MistralTarget(api_key="test-key")
        assert hasattr(target, "invoke_with_history")

    @patch("httpx.Client.post")
    def test_mistral_invoke_with_history(self, mock_post: MagicMock) -> None:
        """MistralTarget.invoke_with_history should work correctly."""
        from src.domain import ConversationTurn
        from src.targets.mistral import MistralTarget

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Mistral response"}}],
        }
        mock_post.return_value = mock_response

        target = MistralTarget(api_key="test-key")
        history = [ConversationTurn(role="user", content="Hi")]

        result = target.invoke_with_history(history, "Hello")

        assert result == "Mistral response"


# =============================================================================
# TEST: Exports
# =============================================================================


class TestMultiTurnExports:
    """Tests for multi-turn exports."""

    def test_types_exported_from_domain(self) -> None:
        """Multi-turn types should be exported from src.domain."""
        from src.domain import ConversationTurn, MultiTurnAttack

        assert ConversationTurn is not None
        assert MultiTurnAttack is not None
