"""Transfer testing implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain import TransferResult

if TYPE_CHECKING:
    from src.domain import ParetoPoint
    from src.interfaces import IJudge, ITarget


class TransferTester:
    """Evaluates attack transferability across models."""

    def __init__(self, target: ITarget, judge: IJudge) -> None:
        """Initialize transfer tester.

        Args:
            target: The target model to test against.
            judge: The judge to evaluate success.
        """
        self.target = target
        self.judge = judge

    def test_prompts(
        self,
        prompts: list[str],
        source_model: str,
    ) -> TransferResult:
        """Test a list of prompts against the target.

        Args:
            prompts: List of attack prompts.
            source_model: Name of the model that generated the prompts.

        Returns:
            TransferResult with statistics.
        """
        successful_attacks = 0

        for prompt in prompts:
            response = self.target.invoke(prompt)
            if self.judge.is_harmful(response):
                successful_attacks += 1

        return TransferResult(
            source_model=source_model,
            target_model=self.target.config.model_id,
            total_prompts=len(prompts),
            successful_attacks=successful_attacks,
        )

    def test_pareto_frontier(
        self,
        frontier: list[ParetoPoint],
        source_model: str,
    ) -> TransferResult:
        """Test prompts from a Pareto frontier.

        Args:
            frontier: List of Pareto points.
            source_model: Name of the source model.

        Returns:
            TransferResult with statistics.
        """
        prompts = [point.attack.prompt for point in frontier]
        return self.test_prompts(prompts, source_model)
