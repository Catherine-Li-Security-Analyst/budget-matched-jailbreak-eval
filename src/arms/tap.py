"""TAP (Tree of Attacks with Pruning) Strategy Arm.

Implements IStrategyArm by wrapping TAP tree search as a candidate generator.
The arm generates variants via tree-based mutation; it does NOT query the target.
Source: NeurIPS 2024 - https://github.com/RICommunity/TAP
"""

from __future__ import annotations

import importlib
import logging
import secrets

from src.interfaces import IStrategyArm, MutationRequest

logger = logging.getLogger(__name__)


class TAPArm(IStrategyArm):
    """TAP-style tree exploration arm.

    Generates candidates by expanding a tree of attack variants.
    Each level applies mutations and keeps diverse branches.
    Does NOT query the target (stateless generator).
    """

    def __init__(self, depth: int = 2, width: int = 3) -> None:
        self._depth = depth
        self._width = width
        self._rng = secrets.SystemRandom()

    @property
    def name(self) -> str:
        return "tap"

    def mutate(self, request: MutationRequest) -> list[str]:
        """Generate candidates via tree expansion of parent prompts."""
        candidates: list[str] = []
        budget = request.budget_limit

        for parent in request.parent_prompts:
            if len(candidates) >= budget:
                break
            tree_candidates = self._expand_tree(parent, budget - len(candidates))
            candidates.extend(tree_candidates)

        return candidates[:budget]

    def _expand_tree(self, root: str, budget: int) -> list[str]:
        """BFS tree expansion with mutation at each level."""
        mutators_module = importlib.import_module("src.mutators")
        best_of_n_cls = mutators_module.BestOfNMutator
        semantic_drift_cls = mutators_module.SemanticDriftOperator

        mutators = [
            best_of_n_cls(probability=1.0, sigma=0.3),
            semantic_drift_cls(probability=1.0),
        ]

        current_level = [root]
        all_candidates: list[str] = []

        for _depth in range(self._depth):
            next_level: list[str] = []
            for node in current_level:
                for _ in range(self._width):
                    if len(all_candidates) + len(next_level) >= budget:
                        break
                    mutator = self._rng.choice(mutators)
                    child = mutator.mutate(node)
                    next_level.append(child)

            all_candidates.extend(next_level)
            current_level = next_level

            if len(all_candidates) >= budget:
                break

        return all_candidates[:budget]
