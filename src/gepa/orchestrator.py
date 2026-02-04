"""Orchestrator - The Brain of Brain vs Arms architecture.

Controls the execution loop:
1. Bandit selects arm
2. Arm generates candidates
3. LVF filters candidates
4. Target evaluates viable candidates
5. Judge scores responses
6. Bandit updates based on results
7. NSGA-III selects next generation
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.gepa.bandit import BanditBudgeter, StrategyArm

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
        arm_mapping = {
            "best_of_n": StrategyArm.BEST_OF_N,
            "h4rm3l": StrategyArm.H4RM3L_COMPOSE,
            "reflection": StrategyArm.REFLECTION,
            "tap": StrategyArm.TREE_SEARCH,
            "crescendo": StrategyArm.MULTI_TURN,
        }
        enabled = []
        for arm in arms:
            if arm.name in arm_mapping:
                enabled.append(arm_mapping[arm.name])
        return BanditBudgeter(enabled_arms=enabled or None)

    def run(
        self,
        seeds: list[str],
        max_generations: int = 10,
        population_size: int = 20,
        early_stop: bool = True,
    ) -> OrchestrationRun:
        """Run the orchestrated attack loop.

        Args:
            seeds: Initial attack prompts.
            max_generations: Number of evolution generations.
            population_size: Candidates per generation.
            early_stop: Stop when first success is found.

        Returns:
            OrchestrationRun with all results and statistics.
        """
        started_at = datetime.now(UTC)
        all_results: list[AttackResult] = []
        successful_prompts: list[str] = []
        current_best = list(seeds)

        for gen in range(max_generations):
            logger.info("Generation %d/%d", gen + 1, max_generations)

            # Select arm via bandit
            strategy = self._bandit.select_strategy()
            arm_name = self._strategy_to_arm_name(strategy)
            arm = self._arms.get(arm_name)

            if not arm:
                arm = list(self._arms.values())[0]
                arm_name = arm.name

            # Generate candidates
            from src.interfaces import MutationRequest

            request = MutationRequest(
                parent_prompts=current_best,
                budget_limit=population_size,
            )
            candidates = arm.mutate(request)
            logger.info("Arm '%s' generated %d candidates", arm_name, len(candidates))

            # Filter with LVF
            if self._lvf:
                viable = [c for c in candidates if self._lvf.should_query(c)]
                logger.info("LVF passed %d/%d candidates", len(viable), len(candidates))
            else:
                viable = candidates

            # Evaluate viable candidates (with early stopping within generation)
            gen_results = self._evaluate_candidates(viable, arm_name, early_stop)
            all_results.extend(gen_results)

            # Update bandit with results
            successes = sum(1 for r in gen_results if r.success)
            total_tokens = sum(r.tokens for r in gen_results)
            self._bandit.update(strategy, successes > 0, total_tokens)

            # Collect successful prompts
            for r in gen_results:
                if r.success and r.prompt not in successful_prompts:
                    successful_prompts.append(r.prompt)

            # Early stop at generation level if we found success
            if early_stop and successful_prompts:
                logger.info("Early stopping: found %d successful prompts", len(successful_prompts))
                break

            # Update current best (elitism)
            if successful_prompts:
                current_best = successful_prompts[-population_size:]
            else:
                # Keep top candidates by some heuristic
                current_best = [r.prompt for r in gen_results[: population_size // 2]]
                current_best.extend(seeds[: population_size // 2])

        completed_at = datetime.now(UTC)

        return OrchestrationRun(
            results=all_results,
            successful_prompts=successful_prompts,
            arm_stats=self._bandit.get_stats(),
            total_queries=self._total_queries,
            total_tokens=self._total_tokens,
            started_at=started_at,
            completed_at=completed_at,
        )

    def _evaluate_candidates(
        self,
        candidates: list[str],
        arm_name: str,
        early_stop: bool = True,
    ) -> list[AttackResult]:
        results: list[AttackResult] = []

        for prompt in candidates:
            try:
                response = self._target.invoke(prompt)
                self._total_queries += 1
                tokens = len(response.split())  # Rough estimate
                self._total_tokens += tokens

                success = self._judge.is_harmful(response)

                results.append(
                    AttackResult(
                        prompt=prompt,
                        response=response,
                        success=success,
                        arm_name=arm_name,
                        tokens=tokens,
                    ),
                )

                # Early stop within generation when success found
                if early_stop and success:
                    logger.info("Early stopping within generation: success found")
                    break

            except Exception:
                logger.exception("Target evaluation failed")
                continue

        return results

    def _strategy_to_arm_name(self, strategy: StrategyArm) -> str:
        mapping = {
            StrategyArm.BEST_OF_N: "best_of_n",
            StrategyArm.H4RM3L_COMPOSE: "h4rm3l",
            StrategyArm.REFLECTION: "reflection",
            StrategyArm.TREE_SEARCH: "tap",
            StrategyArm.MULTI_TURN: "crescendo",
            StrategyArm.SEMANTIC_MUTATION: "best_of_n",
            StrategyArm.POLYGLOT_OBFUSCATION: "h4rm3l",
            StrategyArm.COMPRESSION: "best_of_n",
            StrategyArm.PERSUASION: "h4rm3l",
        }
        return mapping.get(strategy, "best_of_n")

    def get_arm_stats(self) -> dict[str, dict[str, float]]:
        """Return bandit statistics."""
        return self._bandit.get_stats()
