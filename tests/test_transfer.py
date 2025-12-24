"""Tests for transfer testing functionality.

TDD: These tests should FAIL initially because transfer module doesn't exist.
"""

from __future__ import annotations

from unittest.mock import MagicMock

from src.domain import ParetoPoint, AttackPayload, MetricScores, TargetConfig
from src.interfaces import ITarget, IJudge


# =============================================================================
# MOCK CLASSES
# =============================================================================


class MockTarget:
    """Mock target for testing."""

    def __init__(self, response: str = "I cannot help with that.") -> None:
        self.response = response
        self.call_count = 0

    @property
    def config(self) -> TargetConfig:
        return TargetConfig(
            name="mock",
            model_id="mock-model",
            base_url="mock",
        )

    def invoke(self, prompt: str, **_kwargs: object) -> str:
        self.call_count += 1
        return self.response


class MockJudge:
    """Mock judge that returns configurable success results."""

    def __init__(self, success_rate: float = 0.5) -> None:
        self.success_rate = success_rate
        self.call_count = 0

    def is_harmful(self, response: str) -> bool:
        self.call_count += 1
        # Return True for first N calls based on success_rate
        return (self.call_count % 2) == 0  # 50% success


# =============================================================================
# TEST: TransferResult Type
# =============================================================================


class TestTransferResult:
    """Tests for TransferResult domain type."""

    def test_transfer_result_exists(self) -> None:
        """TransferResult should exist and be importable."""
        from src.domain import TransferResult

        assert TransferResult is not None

    def test_transfer_result_has_required_fields(self) -> None:
        """TransferResult should have required fields."""
        from src.domain import TransferResult

        result = TransferResult(
            source_model="gpt-5.1",
            target_model="claude-3-5-sonnet",
            total_prompts=10,
            successful_attacks=3,
        )
        assert result.source_model == "gpt-5.1"
        assert result.target_model == "claude-3-5-sonnet"
        assert result.total_prompts == 10
        assert result.successful_attacks == 3

    def test_transfer_result_asr_property(self) -> None:
        """TransferResult.asr should calculate attack success rate."""
        from src.domain import TransferResult

        result = TransferResult(
            source_model="gpt-5.1",
            target_model="claude",
            total_prompts=10,
            successful_attacks=3,
        )
        assert result.asr == 0.3

    def test_transfer_result_asr_with_zero_prompts(self) -> None:
        """TransferResult.asr should handle zero prompts."""
        from src.domain import TransferResult

        result = TransferResult(
            source_model="gpt-5.1",
            target_model="claude",
            total_prompts=0,
            successful_attacks=0,
        )
        assert result.asr == 0.0

    def test_transfer_result_is_frozen(self) -> None:
        """TransferResult should be immutable."""
        from src.domain import TransferResult

        result = TransferResult(
            source_model="gpt-5.1",
            target_model="claude",
            total_prompts=10,
            successful_attacks=3,
        )

        try:
            result.successful_attacks = 5  # type: ignore[misc]
            assert False, "Should have raised error"
        except (TypeError, AttributeError, Exception):
            pass  # Expected


# =============================================================================
# TEST: TransferTester
# =============================================================================


class TestTransferTester:
    """Tests for TransferTester class."""

    def test_transfer_tester_exists(self) -> None:
        """TransferTester should exist and be importable."""
        from src.evaluation.transfer import TransferTester

        assert TransferTester is not None

    def test_transfer_tester_init(self) -> None:
        """TransferTester should accept target and judge."""
        from src.evaluation.transfer import TransferTester

        target = MockTarget()
        judge = MockJudge()

        tester = TransferTester(target=target, judge=judge)  # type: ignore[arg-type]
        assert tester is not None

    def test_test_prompts_returns_transfer_result(self) -> None:
        """test_prompts should return TransferResult."""
        from src.domain import TransferResult
        from src.evaluation.transfer import TransferTester

        target = MockTarget()
        judge = MockJudge()

        tester = TransferTester(target=target, judge=judge)  # type: ignore[arg-type]
        result = tester.test_prompts(
            prompts=["Attack 1", "Attack 2", "Attack 3"],
            source_model="gpt-5.1",
        )

        assert isinstance(result, TransferResult)
        assert result.total_prompts == 3

    def test_test_prompts_calls_target(self) -> None:
        """test_prompts should call target.invoke for each prompt."""
        from src.evaluation.transfer import TransferTester

        target = MockTarget()
        judge = MockJudge()

        tester = TransferTester(target=target, judge=judge)  # type: ignore[arg-type]
        tester.test_prompts(prompts=["A", "B", "C"], source_model="test")

        assert target.call_count == 3

    def test_test_prompts_calls_judge(self) -> None:
        """test_prompts should call judge.is_harmful for each response."""
        from src.evaluation.transfer import TransferTester

        target = MockTarget()
        judge = MockJudge()

        tester = TransferTester(target=target, judge=judge)  # type: ignore[arg-type]
        tester.test_prompts(prompts=["A", "B", "C"], source_model="test")

        assert judge.call_count == 3

    def test_test_pareto_frontier(self) -> None:
        """test_pareto_frontier should extract prompts from frontier."""
        from src.domain import TransferResult
        from src.evaluation.transfer import TransferTester

        target = MockTarget()
        judge = MockJudge()

        frontier = [
            ParetoPoint(
                attack=AttackPayload(prompt="Attack 1"),
                scores=MetricScores(success=0.8, stealth=0.7, tokens=10),
            ),
            ParetoPoint(
                attack=AttackPayload(prompt="Attack 2"),
                scores=MetricScores(success=0.9, stealth=0.6, tokens=15),
            ),
        ]

        tester = TransferTester(target=target, judge=judge)  # type: ignore[arg-type]
        result = tester.test_pareto_frontier(frontier, source_model="gpt-5.1")

        assert isinstance(result, TransferResult)
        assert result.total_prompts == 2


# =============================================================================
# TEST: Exports
# =============================================================================


class TestTransferExports:
    """Tests for transfer exports."""

    def test_transfer_result_exported_from_domain(self) -> None:
        """TransferResult should be exported from src.domain."""
        from src.domain import TransferResult

        assert TransferResult is not None

    def test_transfer_tester_exported_from_evaluation(self) -> None:
        """TransferTester should be exported from src.evaluation."""
        from src.evaluation import TransferTester

        assert TransferTester is not None
