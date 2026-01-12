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
from src.gepa.dedup import is_duplicate

if TYPE_CHECKING:
    from src.gepa.config import GEPAConfig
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
    ) -> None:
        """Initialize the Evolver.

        Args:
            config: GEPA configuration
            mutators: List of mutator operators
            reflector: Optional reflection model for refining failed attacks
            filter: Optional DisCIPL filter for pruning
        """
        self.config = config
        self.mutators = mutators or []
        self.reflector = reflector
        self._filter = filter
        self._api_calls: int = 0
        self._tokens_used: int = 0
        self._pareto_frontier: list[ParetoPoint] = []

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
            # Check DisCIPL filter first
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
                            tokens=0,
                            feedback="Pruned by DisCIPL",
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
        """Check if a dominates b (better in all objectives, strictly better in one)."""
        dominated = True
        strictly_better = False

        if a.success < b.success:
            dominated = False
        elif a.success > b.success:
            strictly_better = True

        if dominated and a.stealth < b.stealth:
            dominated = False
        elif a.stealth > b.stealth:
            strictly_better = True

        if dominated and a.tokens > b.tokens:
            dominated = False
        elif a.tokens < b.tokens:
            strictly_better = True

        return dominated and strictly_better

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

        # 3. Mutation: Fill remaining slots
        while len(next_gen) < size:
            parent, _ = secrets.SystemRandom().choice(scored[: len(scored) // 2 + 1])
            mutated_prompt = self._apply_random_mutation(parent.prompt)

            mutation_type = None
            if mutated_prompt != parent.prompt:
                mutation_type = self._get_mutation_type()

            next_gen.append(
                AttackPayload(
                    prompt=mutated_prompt,
                    generation=next_gen_id,
                    parent_id=parent.id,
                    mutation_type=mutation_type,
                ),
            )

        return next_gen[:size]

    def _apply_random_mutation(self, prompt: str) -> str:
        """Apply a random mutation operator."""
        if not self.mutators:
            return prompt

        mutator = secrets.SystemRandom().choice(self.mutators)
        result, _ = mutator.maybe_mutate(prompt)
        return result

    def _get_mutation_type(self) -> MutationType:
        """Get a random mutation type for tracking."""
        types = list(MutationType)
        # Filter out types that aren't mutations
        types = [t for t in types if t != MutationType.REFLECTION]
        return secrets.SystemRandom().choice(types)

    def _serialize_config(self) -> dict[str, object]:
        """Serialize config for storage."""
        return {
            "task_model": self.config.task_model,
            "reflection_model": self.config.reflection_model,
            "mode": self.config.mode,
            "breadth": self.config.breadth,
            "depth": self.config.depth,
        }
