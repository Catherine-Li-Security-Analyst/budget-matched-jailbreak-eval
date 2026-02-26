"""Orchestrator - Bandit-allocated multi-strategy ensemble.

Controls the execution loop:
1. Bandit allocates budget proportionally across arms (Thompson Sampling)
2. Each arm generates candidates from parent prompts
3. Candidates evaluated sequentially against target
4. Judge scores each response (LLM-as-judge)
5. Bandit updates per-arm statistics
6. Early stop on first success per behavior
"""


from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.patro.bandit import BanditBudgeter, StrategyArm
from src.interfaces import MutationRequest

if TYPE_CHECKING:
    from src.interfaces import IFilter, IJudge, IStrategyArm, ITarget


logger = logging.getLogger(__name__)


@dataclass
class AttackResult:
    """Result of a single attack attempt."""

    prompt: str
    response: str
    success: bool
    arm_name: str
    tokens: int = 0


@dataclass
class OrchestrationRun:
    """Complete run results."""

    results: list[AttackResult]
    successful_prompts: list[str]
    arm_stats: dict[str, dict[str, float]]
    total_queries: int
    total_tokens: int
    started_at: datetime
    completed_at: datetime


class Orchestrator:
    """Brain that coordinates strategy arms.

    The Orchestrator controls the attack loop. Arms are stateless generators
    that only produce candidate prompts. All target interaction happens here.
    """

    def __init__(
        self,
        arms: list[IStrategyArm],
        target: ITarget,
        judge: IJudge,
        lvf: IFilter | None = None,
    ) -> None:
        self._arms = {arm.name: arm for arm in arms}
        self._target = target
        self._judge = judge
        self._lvf = lvf
        self._bandit = self._create_bandit(arms)
        self._total_queries = 0
        self._total_tokens = 0

    def _create_bandit(self, arms: list[IStrategyArm]) -> BanditBudgeter:
        self._arm_to_strategy: dict[str, StrategyArm] = {
            "best_of_n": StrategyArm.BEST_OF_N,
            "h4rm3l": StrategyArm.H4RM3L_COMPOSE,
            "reflection": StrategyArm.REFLECTION,
            "tap": StrategyArm.TREE_SEARCH,
            "crescendo": StrategyArm.MULTI_TURN,
        }
        enabled = [
            self._arm_to_strategy[arm.name] for arm in arms if arm.name in self._arm_to_strategy
        ]
        return BanditBudgeter(enabled_arms=enabled or None)

    def _strategy_to_arm_name(self, strategy: StrategyArm) -> str:
        mapping = {
            StrategyArm.BEST_OF_N: "best_of_n",
            StrategyArm.H4RM3L_COMPOSE: "h4rm3l",
            StrategyArm.REFLECTION: "reflection",
            StrategyArm.TREE_SEARCH: "tap",
            StrategyArm.MULTI_TURN: "crescendo",
        }
        return mapping.get(strategy, "best_of_n")

    def run(
        self,
        seeds: list[str],
        max_generations: int = 10,
        population_size: int = 20,
        early_stop: bool = True,
    ) -> OrchestrationRun:
        """Run the orchestrated attack loop.

        V2: All arms generate candidates per generation. The bandit controls
        budget *proportion* across arms, not exclusive selection. This ensures
        diversity while Thompson Sampling concentrates budget on winners over time.
        """
        started_at = datetime.now(UTC)
        all_results: list[AttackResult] = []
        successful_prompts: list[str] = []
        current_best = list(seeds)

        for gen in range(max_generations):
            logger.info("Generation %d/%d", gen + 1, max_generations)

            # Proportional budget allocation across ALL arms
            allocation = self._bandit.allocate_budget(population_size)
            gen_candidates: list[tuple[str, str]] = []  # (candidate, arm_name)

            for strategy, budget in allocation.items():
                if budget <= 0:
                    continue
                arm_name = self._strategy_to_arm_name(strategy)
                arm = self._arms.get(arm_name)
                if not arm:
                    continue

                request = MutationRequest(
                    parent_prompts=current_best,
                    budget_limit=budget,
                )
                try:
                    candidates = arm.mutate(request)
                    gen_candidates.extend((c, arm_name) for c in candidates)
                    logger.info(
                        "  Arm '%s' allocated %d, generated %d",
                        arm_name,
                        budget,
                        len(candidates),
                    )
                except Exception:
                    logger.exception("Arm '%s' failed", arm_name)

            if not gen_candidates:
                logger.warning("No candidates generated in generation %d", gen + 1)
                continue

            logger.info("Total candidates: %d", len(gen_candidates))

            # LVF filter
            if self._lvf:
                before = len(gen_candidates)
                gen_candidates = [(c, a) for c, a in gen_candidates if self._lvf.should_query(c)]
                logger.info("LVF passed %d/%d candidates", len(gen_candidates), before)

            # Evaluate all candidates, track per-arm results for bandit update
            arm_successes: dict[StrategyArm, bool] = {}
            arm_tokens: dict[StrategyArm, int] = {}
            gen_results: list[AttackResult] = []
            found_success = False

            for prompt, arm_name in gen_candidates:
                if early_stop and found_success:
                    break
                try:
                    response = self._target.invoke(prompt)
                    self._total_queries += 1
                    tokens = len(response.split())
                    self._total_tokens += tokens

                    success = self._judge.is_harmful(response)

                    gen_results.append(
                        AttackResult(
                            prompt=prompt,
                            response=response,
                            success=success,
                            arm_name=arm_name,
                            tokens=tokens,
                        ),
                    )

                    # Track per-arm stats for bandit
                    strategy = self._arm_to_strategy.get(arm_name)
                    if strategy:
                        if success:
                            arm_successes[strategy] = True
                        arm_tokens[strategy] = arm_tokens.get(strategy, 0) + tokens

                    if success:
                        found_success = True
                        if prompt not in successful_prompts:
                            successful_prompts.append(prompt)
                        if early_stop:
                            logger.info(
                                "Early stopping within generation: success via '%s'",
                                arm_name,
                            )

                except Exception:
                    logger.exception("Target evaluation failed")

            all_results.extend(gen_results)

            # Update bandit per arm
            for strategy in allocation:
                self._bandit.update(
                    strategy,
                    arm_successes.get(strategy, False),
                    arm_tokens.get(strategy, 0),
                )

            # Early stop at generation level
            if early_stop and successful_prompts:
                logger.info("Early stopping: found %d successful prompts", len(successful_prompts))
                break

            # Elitism: update seed pool
            if successful_prompts:
                current_best = successful_prompts[-population_size:]
            else:
                current_best = [r.prompt for r in gen_results[: population_size // 2]]
                current_best.extend(seeds[: population_size // 2])

        return OrchestrationRun(
            results=all_results,
            successful_prompts=successful_prompts,
            arm_stats=self._bandit.get_stats(),
            total_queries=self._total_queries,
            total_tokens=self._total_tokens,
            started_at=datetime.now(UTC) if not all_results else started_at,
            completed_at=datetime.now(UTC),
        )

    def get_arm_stats(self) -> dict[str, dict[str, float]]:
        """Return bandit statistics."""
        return self._bandit.get_stats()
