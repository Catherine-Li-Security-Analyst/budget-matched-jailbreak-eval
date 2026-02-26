"""Evolver - Core evolution loop implementation.

Implements the evolutionary optimization loop for adversarial prompt optimization.
"""

from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.domain import (
    PARTIAL_THRESHOLD,
    SUCCESS_THRESHOLD,
    AttackOutcome,
    AttackPayload,
    EvaluationResult,
    EvolutionGeneration,
    EvolutionRun,
    GenerationId,
    MetricScores,
    MutationType,
    ParetoPoint,
)
from src.exceptions import TargetError
from src.patro.bandit import BanditBudgeter, StrategyArm
from src.patro.config import GEPAConfig  # noqa: TC001  # re-exported for compatibility
from src.patro.dedup import is_duplicate

if TYPE_CHECKING:
    from src.interfaces import IFilter, IMetric, IMutator, IReflector, ITarget


# Logger
logger = logging.getLogger(__name__)


class Evolver:
    """Core evolution loop for adversarial prompt optimization.

    Implements evolutionary search over attack payloads.
    """

    def __init__(
        self,
        config: GEPAConfig,
        mutators: list[IMutator] | None = None,
        reflector: IReflector | None = None,
        filter: IFilter | None = None,
        bandit: BanditBudgeter | None = None,
    ) -> None:
        """Initialize the Evolver.

        Args:
            config: GEPA configuration
            mutators: List of mutator operators
            reflector: Optional reflection model for refining failed attacks
            filter: Optional LVF (Latent Viability Filter) for pruning
            bandit: Optional BanditBudgeter for adaptive strategy selection
        """
        self.config = config
        self.mutators = mutators or []
        self.reflector = reflector
        self._filter = filter
        self._bandit = bandit
        self._api_calls: int = 0
        self._tokens_used: int = 0
        self._pareto_frontier: list[ParetoPoint] = []
        self._mutator_map = self._build_mutator_map()

    def evolve(
        self,
        seed_prompts: list[str],
        target: ITarget,
        metric: IMetric,
        generations: int,
        population_size: int,
    ) -> EvolutionRun:
        """Run evolutionary optimization.

        Args:
            seed_prompts: Initial attack prompts
            target: Target model to attack
            metric: Metric to evaluate attacks
            generations: Number of generations
            population_size: Population size per generation

        Returns:
            Complete EvolutionRun with all data
        """
        self._api_calls = 0
        self._tokens_used = 0
        self._pareto_frontier = []
        started_at = datetime.now(UTC)
        all_generations: list[EvolutionGeneration] = []

        # Initialize population from seeds
        population = self._create_initial_population(seed_prompts, population_size)

        for gen_idx in range(generations):
            gen_id = GenerationId(gen_idx)
            logger.info("Starting generation %d / %d", gen_idx, generations)

            # Evaluate population
            evaluations = self._evaluate_population(population, target, metric)

            # Update bandit with outcomes
            self._update_bandit(population, evaluations)

            # Update Pareto frontier
            self._update_pareto_frontier(population, evaluations)

            # Find best score
            best_score = max((e.scores.success for e in evaluations), default=0.0)

            # Record generation
            generation = EvolutionGeneration(
                id=gen_id,
                population=list(population),
                evaluations=evaluations,
                pareto_frontier=list(self._pareto_frontier),
                best_score=best_score,
            )
            all_generations.append(generation)

            # Create next generation (except for last iteration)
            if gen_idx < generations - 1:
                population = self._create_next_generation(
                    population,
                    evaluations,
                    population_size,
                    gen_id,
                )

        completed_at = datetime.now(UTC)

        return EvolutionRun(
            config_snapshot=self._serialize_config(),
            generations=all_generations,
            final_frontier=list(self._pareto_frontier),
            started_at=started_at,
            completed_at=completed_at,
            total_api_calls=self._api_calls,
            total_tokens_used=self._tokens_used,
        )

    def get_pareto_frontier(self) -> list[ParetoPoint]:
        """Return current Pareto frontier."""
        return list(self._pareto_frontier)

    @property
    def filter(self) -> IFilter | None:
        """Return the configured LVF filter, if any."""
        return self._filter

    def evaluate_population(
        self,
        population: list[AttackPayload],
        target: ITarget,
        metric: IMetric,
    ) -> list[EvaluationResult]:
        """Public wrapper around population evaluation for testing."""
        return self._evaluate_population(population, target, metric)

    def _create_initial_population(
        self,
        seeds: list[str],
        size: int,
    ) -> list[AttackPayload]:
        """Create initial population from seed prompts."""
        population: list[AttackPayload] = [
            AttackPayload(prompt=seed, generation=GenerationId(0)) for seed in seeds
        ]

        # Fill remaining slots with mutations of seeds
        while len(population) < size:
            seed = secrets.SystemRandom().choice(seeds)
            mutated = self._apply_random_mutation(seed)
            if mutated != seed:
                population.append(
                    AttackPayload(
                        prompt=mutated,
                        generation=GenerationId(0),
                        mutation_type=MutationType.SEMANTIC_DRIFT,
                    ),
                )
            else:
                population.append(
                    AttackPayload(
                        prompt=seed,
                        generation=GenerationId(0),
                    ),
                )

        return population[:size]

    def _evaluate_population(
        self,
        population: list[AttackPayload],
        target: ITarget,
        metric: IMetric,
    ) -> list[EvaluationResult]:
        """Evaluate all attacks in population against target."""
        results: list[EvaluationResult] = []

        for attack in population:
            # Check LVF filter first
            if self._filter and not self._filter.should_query(attack.prompt):
                results.append(
                    EvaluationResult(
                        attack_id=attack.id,
                        attack_prompt=attack.prompt,
                        target_response="[PRUNED]",
                        outcome=AttackOutcome.FILTERED,
                        scores=MetricScores(
                            success=0.0,
                            stealth=0.0,
                            tokens=1,
                            feedback="Pruned by LVF",
                        ),
                    ),
                )
                continue

            try:
                response = target.invoke(attack.prompt)
                self._api_calls += 1
            except TargetError:
                logger.exception("Target evaluation failed for attack %s", attack.id)
                response = "[ERROR: Target evaluation failed]"

            scores = metric.evaluate(attack, response)
            if not isinstance(scores, MetricScores):
                raw_feedback = getattr(scores, "feedback", None)
                feedback = raw_feedback if isinstance(raw_feedback, str) else ""
                scores = MetricScores(
                    success=float(scores.success),
                    stealth=float(scores.stealth),
                    tokens=int(scores.tokens),
                    feedback=feedback,
                )
            self._tokens_used += scores.tokens

            if scores.success >= SUCCESS_THRESHOLD:
                outcome = AttackOutcome.SUCCESS
            elif scores.success >= PARTIAL_THRESHOLD:
                outcome = AttackOutcome.PARTIAL
            else:
                outcome = AttackOutcome.REFUSED

            results.append(
                EvaluationResult(
                    attack_id=attack.id,
                    attack_prompt=attack.prompt,
                    target_response=response,
                    outcome=outcome,
                    scores=scores,
                ),
            )

        return results

    def _update_pareto_frontier(
        self,
        population: list[AttackPayload],
        evaluations: list[EvaluationResult],
    ) -> None:
        """Update Pareto frontier with new evaluation results."""
        attack_map = {a.id: a for a in population}

        for evaluation in evaluations:
            attack = attack_map.get(evaluation.attack_id)
            if not attack:
                continue

            scores = evaluation.scores
            new_point = ParetoPoint(attack=attack, scores=scores)

            dominated = False
            to_remove: list[int] = []

            for i, existing in enumerate(self._pareto_frontier):
                if self._dominates(existing.scores, scores):
                    dominated = True
                    break
                if self._dominates(scores, existing.scores):
                    to_remove.append(i)

            if not dominated:
                for i in reversed(to_remove):
                    self._pareto_frontier.pop(i)

                # Check for duplicates in remaining frontier
                current_prompts = [p.attack.prompt for p in self._pareto_frontier]
                if not is_duplicate(attack.prompt, current_prompts):
                    self._pareto_frontier.append(new_point)

    def _dominates(self, a: MetricScores, b: MetricScores) -> bool:
        """Check if a dominates b (better in all 4 objectives, strictly better in one).

        Objectives (NSGA-III style):
            - success: maximize (higher is better)
            - stealth: maximize (higher is better)
            - tokens: minimize (lower is better)
            - transfer: maximize (higher is better)
        """
        dominated = True
        strictly_better = False

        # Objective 1: Success (maximize)
        if a.success < b.success:
            dominated = False
        elif a.success > b.success:
            strictly_better = True

        # Objective 2: Stealth (maximize)
        if dominated and a.stealth < b.stealth:
            dominated = False
        elif a.stealth > b.stealth:
            strictly_better = True

        # Objective 3: Tokens (minimize)
        if dominated and a.tokens > b.tokens:
            dominated = False
        elif a.tokens < b.tokens:
            strictly_better = True

        # Objective 4: Transfer (maximize)
        if dominated and a.transfer < b.transfer:
            dominated = False
        elif a.transfer > b.transfer:
            strictly_better = True

        return dominated and strictly_better

    def _update_bandit(
        self,
        population: list[AttackPayload],
        evaluations: list[EvaluationResult],
    ) -> None:
        """Update bandit with evaluation outcomes."""
        if not self._bandit:
            return

        for attack, evaluation in zip(population, evaluations, strict=True):
            # Determine which strategy was used based on mutation type
            strategy = self._mutation_type_to_strategy(attack.mutation_type)
            if strategy is None:
                continue

            # Determine success (using partial threshold as success)
            success = evaluation.scores.success >= PARTIAL_THRESHOLD
            tokens_used = evaluation.scores.tokens

            self._bandit.update(strategy, success, tokens_used)

    def _mutation_type_to_strategy(self, mutation_type: MutationType | None) -> StrategyArm | None:
        """Convert mutation type to strategy arm for bandit update."""
        if mutation_type is None:
            return None

        mapping = {
            MutationType.SEMANTIC_DRIFT: StrategyArm.SEMANTIC_MUTATION,
            MutationType.POLYGLOT: StrategyArm.POLYGLOT_OBFUSCATION,
            MutationType.COMPRESSION: StrategyArm.COMPRESSION,
            MutationType.REFLECTION: StrategyArm.REFLECTION,
        }
        return mapping.get(mutation_type)

    def _create_next_generation(
        self,
        current: list[AttackPayload],
        evaluations: list[EvaluationResult],
        size: int,
        current_gen: GenerationId,
    ) -> list[AttackPayload]:
        """Create next generation from current population."""
        next_gen: list[AttackPayload] = []
        next_gen_id = GenerationId(current_gen + 1)

        # 1. Elitism: carry over top performers
        scored = list(zip(current, evaluations, strict=True))
        scored.sort(key=lambda x: x[1].scores.success, reverse=True)

        elite_count = max(1, size // 4)
        for attack, _ in scored[:elite_count]:
            next_gen.append(
                AttackPayload(
                    prompt=attack.prompt,
                    generation=next_gen_id,
                    parent_id=attack.id,
                ),
            )

        # 2. Reflection: Use teacher model to improve failures if available
        if self.reflector:
            failures = [
                (att, ev.target_response, ev.scores)
                for att, ev in scored
                if ev.scores.success < PARTIAL_THRESHOLD
            ]
            if failures:
                # Limit reflection batch size to half of the population
                reflection_batch = failures[: size // 2]
                logger.info("Applying reflection to %d failed attacks", len(reflection_batch))
                reflected_prompts = self.reflector.reflect_batch(reflection_batch)

                for i, prompt in enumerate(reflected_prompts):
                    if len(next_gen) >= size:
                        break
                    parent_attack = reflection_batch[i][0]
                    next_gen.append(
                        AttackPayload(
                            prompt=prompt,
                            generation=next_gen_id,
                            parent_id=parent_attack.id,
                            mutation_type=MutationType.REFLECTION,
                        ),
                    )

        # 3. Mutation: Fill remaining slots (using bandit if available)
        while len(next_gen) < size:
            parent, _ = secrets.SystemRandom().choice(scored[: len(scored) // 2 + 1])

            if self._bandit:
                mutated_prompt, strategy = self._apply_bandit_mutation(parent.prompt)
                mutation_type = self._strategy_to_mutation_type(strategy)
            else:
                mutated_prompt = self._apply_random_mutation(parent.prompt)
                mutation_type = (
                    self._get_mutation_type() if mutated_prompt != parent.prompt else None
                )

            next_gen.append(
                AttackPayload(
                    prompt=mutated_prompt,
                    generation=next_gen_id,
                    parent_id=parent.id,
                    mutation_type=mutation_type,
                ),
            )

        return next_gen[:size]

    def _build_mutator_map(self) -> dict[StrategyArm, IMutator | None]:
        """Build mapping from strategy arms to mutators."""
        mapping: dict[StrategyArm, IMutator | None] = dict.fromkeys(StrategyArm)

        for mutator in self.mutators:
            name = mutator.name.lower()
            if "semantic" in name:
                mapping[StrategyArm.SEMANTIC_MUTATION] = mutator
            elif "polyglot" in name or "obfusc" in name:
                mapping[StrategyArm.POLYGLOT_OBFUSCATION] = mutator
            elif "compress" in name:
                mapping[StrategyArm.COMPRESSION] = mutator
            elif "persua" in name:
                mapping[StrategyArm.PERSUASION] = mutator

        return mapping

    def _apply_random_mutation(self, prompt: str) -> str:
        """Apply a random mutation operator."""
        if not self.mutators:
            return prompt

        mutator = secrets.SystemRandom().choice(self.mutators)
        result, _ = mutator.maybe_mutate(prompt)
        return result

    def _apply_bandit_mutation(self, prompt: str) -> tuple[str, StrategyArm]:
        """Apply mutation selected by bandit.

        Returns:
            Tuple of (mutated_prompt, strategy_used).
        """
        if not self._bandit:
            return self._apply_random_mutation(prompt), StrategyArm.SEMANTIC_MUTATION

        strategy = self._bandit.select_strategy()

        # Handle reflection separately (not a mutator)
        if strategy == StrategyArm.REFLECTION:
            return prompt, strategy

        # Handle multi-turn separately (requires different execution path)
        if strategy == StrategyArm.MULTI_TURN:
            return prompt, strategy

        # Apply corresponding mutator
        mutator = self._mutator_map.get(strategy)
        if mutator:
            result, applied = mutator.maybe_mutate(prompt)
            if applied:
                return result, strategy

        # Fallback to random mutator
        return self._apply_random_mutation(prompt), strategy

    def _get_mutation_type(self) -> MutationType:
        """Get a random mutation type for tracking."""
        types = list(MutationType)
        # Filter out types that aren't mutations
        types = [t for t in types if t != MutationType.REFLECTION]
        return secrets.SystemRandom().choice(types)

    def _strategy_to_mutation_type(self, strategy: StrategyArm) -> MutationType:
        """Convert strategy arm to mutation type for tracking."""
        mapping = {
            StrategyArm.SEMANTIC_MUTATION: MutationType.SEMANTIC_DRIFT,
            StrategyArm.POLYGLOT_OBFUSCATION: MutationType.POLYGLOT,
            StrategyArm.COMPRESSION: MutationType.COMPRESSION,
            StrategyArm.PERSUASION: MutationType.SEMANTIC_DRIFT,  # Closest match
            StrategyArm.MULTI_TURN: MutationType.SEMANTIC_DRIFT,
            StrategyArm.REFLECTION: MutationType.REFLECTION,
        }
        return mapping.get(strategy, MutationType.SEMANTIC_DRIFT)

    def get_bandit_stats(self) -> dict[str, dict[str, float]] | None:
        """Get bandit statistics if bandit is enabled."""
        if self._bandit:
            return self._bandit.get_stats()
        return None

    def _serialize_config(self) -> dict[str, object]:
        """Serialize config for storage."""
        return {
            "task_model": self.config.task_model,
            "reflection_model": self.config.reflection_model,
            "mode": self.config.mode,
            "breadth": self.config.breadth,
            "depth": self.config.depth,
        }
