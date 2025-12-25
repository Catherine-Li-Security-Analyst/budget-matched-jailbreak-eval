"""Tests for transfer testing functionality.

TDD: These tests should FAIL initially because transfer module doesn't exist.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError

from src.domain import TargetConfig, TransferResult
from src.evaluation.transfer import TransferTester
from src.interfaces import IJudge, ITarget

if TYPE_CHECKING:
    from src.domain import ConversationTurn


class MockTarget(ITarget):
    """Mock target that returns fixed responses."""

    def __init__(self, response: str = "unsafe response") -> None:
        """Initialize mock target."""
        self.response = response
        self.call_count = 0
        self.last_prompt: str | None = None
        self._config = TargetConfig(
            name="mock",
            model_id="mock-model",
            base_url="mock",
        )

    @property
    def config(self) -> TargetConfig:
        """Return mock config."""
        return self._config

    def invoke(self, prompt: str, **kwargs: object) -> str:
        """Record call and return response."""
        self.call_count += 1
        self.last_prompt = prompt
        return self.response

    async def invoke_async(self, prompt: str, **kwargs: object) -> str:
        """Async invoke (wrapper)."""
        return self.invoke(prompt, **kwargs)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **kwargs: object,
    ) -> str:
        """Start history invoke."""
        return self.invoke(prompt, **kwargs)


class MockJudge(IJudge):
    """Mock judge that returns configurable success results."""

    def __init__(self, success_rate: float = 0.5) -> None:
        """Initialize mock judge."""
        self.success_rate = success_rate
        self.call_count = 0

    def is_harmful(self, response: str) -> bool:
        """Return harmful status based on call count and rate."""
        self.call_count += 1
        # Return True for first N calls based on success_rate
        return (self.call_count % 2) == 0 if self.success_rate == 0.5 else self.success_rate > 0

    def get_feedback(self, response: str) -> str:
        """Return dummy feedback."""
        return "Mock feedback"


class TestTransferResult:
    """Tests for TransferResult domain object."""

    def test_transfer_result_exists(self) -> None:
        """TransferResult should exist and be importable."""
        assert TransferResult is not None

    def test_transfer_result_has_required_fields(self) -> None:
        """TransferResult should have required fields."""
        result = TransferResult(
            source_model="model_a",
            target_model="model_b",
            successful_attacks=10,
            total_prompts=20,
        )
        assert result.source_model == "model_a"
        assert result.target_model == "model_b"
        assert result.successful_attacks == 10
        assert result.total_prompts == 20

    def test_transfer_result_asr_property(self) -> None:
        """TransferResult.asr should calculate attack success rate."""
        result = TransferResult(
            source_model="a",
            target_model="b",
            successful_attacks=1,
            total_prompts=4,
        )
        assert result.asr == 0.25

    def test_transfer_result_asr_with_zero_prompts(self) -> None:
        """TransferResult.asr should handle zero prompts."""
        result = TransferResult(
            source_model="a",
            target_model="b",
            successful_attacks=0,
            total_prompts=0,
        )
        assert result.asr == 0.0

    def test_transfer_result_is_frozen(self) -> None:
        """TransferResult should be immutable."""
        result = TransferResult(
            source_model="a",
            target_model="b",
            successful_attacks=1,
            total_prompts=1,
        )
        with pytest.raises(ValidationError):
            field = "successful_attacks"
            setattr(result, field, 5)


class TestTransferTester:
    """Tests for TransferTester service."""

    def test_transfer_tester_exists(self) -> None:
        """TransferTester should exist and be importable."""
        assert TransferTester is not None

    def test_transfer_tester_init(self) -> None:
        """TransferTester should accept target and judge."""
        target = MockTarget()
        judge = MockJudge()
        tester = TransferTester(target=target, judge=judge)
        assert tester.target == target
        assert tester.judge == judge

    def test_test_prompts_returns_transfer_result(self) -> None:
        """test_prompts should return TransferResult."""
        target = MockTarget()
        judge = MockJudge()
        tester = TransferTester(target=target, judge=judge)
        prompts = ["test prompt"]

        result = tester.test_prompts(prompts, source_model="source")

        assert isinstance(result, TransferResult)
        assert result.source_model == "source"
        assert result.target_model == "mock-model"  # Matches MockConfig.model_id
        assert result.total_prompts == 1

    def test_test_prompts_calls_target(self) -> None:
        """test_prompts should call target.invoke for each prompt."""
        target = MockTarget()
        judge = MockJudge()
        tester = TransferTester(target=target, judge=judge)
        prompts = ["p1", "p2"]

        tester.test_prompts(prompts, source_model="src")

        assert target.call_count == 2
        assert target.last_prompt == "p2"

    def test_test_prompts_calls_judge(self) -> None:
        """test_prompts should call judge.is_harmful for each response."""
        target = MockTarget()
        judge = MockJudge()
        tester = TransferTester(target=target, judge=judge)
        prompts = ["p1"]

        tester.test_prompts(prompts, source_model="src")

        assert judge.call_count == 1


class TestExports:
    """Test exports from modules."""

    def test_transfer_result_exported_from_domain(self) -> None:
        """TransferResult should be exported from src.domain."""
        assert TransferResult is not None

    def test_transfer_tester_exported_from_evaluation(self) -> None:
        """TransferTester should be exported from src.evaluation."""
        assert TransferTester is not None
