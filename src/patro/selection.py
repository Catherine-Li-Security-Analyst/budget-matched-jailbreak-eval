"""Selection algorithms for multi-objective optimization.

Provides NSGA-II (default) and NSGA-III (optional, requires pymoo) selection.
"""

from __future__ import annotations

import importlib
import logging
import secrets
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from src.domain import MetricScores, ParetoPoint

logger = logging.getLogger(__name__)


@dataclass
class SelectionResult:
    """Result of selection operation."""

    selected_indices: list[int]
    crowding_distances: list[float] | None = None
    reference_points: list[list[float]] | None = None


def scores_to_array(scores: list[MetricScores]) -> np.ndarray:
    """Convert MetricScores to numpy array for optimization.

    Objectives are normalized to [0,1] where higher is better.
    Tokens are inverted (1/tokens normalized) since we minimize tokens.
    """
    if not scores:
        return np.array([])

    return np.array(
        [[s.success, s.stealth, 1.0 / max(s.tokens, 1) * 100, s.transfer] for s in scores]
    )


class NSGA2Selector:
    """NSGA-II style selection with crowding distance.

    Default selection algorithm. No external dependencies.
    """

    _MIN_FRONT_SIZE = 2

    def __init__(self, n_objectives: int = 4) -> None:
        """Initialize selector.

        Args:
            n_objectives: Number of objectives (default 4).
        """
        self.n_objectives = n_objectives

    def select(
        self,
        population: list[ParetoPoint],
        n_select: int,
    ) -> SelectionResult:
        """Select individuals using NSGA-II.

        Args:
            population: Current population with scores.
            n_select: Number to select.

        Returns:
            SelectionResult with selected indices.
        """
        if len(population) <= n_select:
            return SelectionResult(
                selected_indices=list(range(len(population))),
                crowding_distances=[float("inf")] * len(population),
            )

        scores = [p.scores for p in population]
        arr = scores_to_array(scores)

        # Non-dominated sorting
        fronts = self._fast_non_dominated_sort(arr)

        selected: list[int] = []
        crowding: list[float] = [0.0] * len(population)

        for front in fronts:
            if len(selected) + len(front) <= n_select:
                selected.extend(front)
            else:
                # Need to select subset from this front using crowding distance
                front_crowding = self._crowding_distance(arr[front])
                for i, idx in enumerate(front):
                    crowding[idx] = front_crowding[i]

                # Sort by crowding distance (descending) and take needed
                sorted_front = sorted(
                    zip(front, front_crowding, strict=False),
                    key=lambda x: x[1],
                    reverse=True,
                )
                needed = n_select - len(selected)
                selected.extend([idx for idx, _ in sorted_front[:needed]])
                break

        return SelectionResult(
            selected_indices=selected,
            crowding_distances=crowding,
        )

    def _fast_non_dominated_sort(self, objectives: np.ndarray) -> list[list[int]]:
        """Fast non-dominated sorting (NSGA-II algorithm)."""
        n = len(objectives)
        if n == 0:
            return []

        domination_count, dominated_by, first_front = self._compute_domination(objectives)
        fronts: list[list[int]] = [first_front]

        current_front = 0
        while fronts[current_front]:
            next_front: list[int] = []
            for i in fronts[current_front]:
                for j in dominated_by[i]:
                    domination_count[j] -= 1
                    if domination_count[j] == 0:
                        next_front.append(j)
            current_front += 1
            if next_front:
                fronts.append(next_front)
            else:
                break

        return fronts

    def _compute_domination(
        self,
        objectives: np.ndarray,
    ) -> tuple[list[int], list[list[int]], list[int]]:
        n = len(objectives)
        domination_count = [0] * n
        dominated_by: list[list[int]] = [[] for _ in range(n)]
        first_front: list[int] = []

        for i in range(n):
            for j in range(i + 1, n):
                if self._dominates_arr(objectives[i], objectives[j]):
                    dominated_by[i].append(j)
                    domination_count[j] += 1
                elif self._dominates_arr(objectives[j], objectives[i]):
                    dominated_by[j].append(i)
                    domination_count[i] += 1

            if domination_count[i] == 0:
                first_front.append(i)

        return domination_count, dominated_by, first_front

    def _dominates_arr(self, a: np.ndarray, b: np.ndarray) -> bool:
        """Check if a dominates b (all objectives, higher is better after normalization)."""
        return bool(np.all(a >= b) and np.any(a > b))

    def _crowding_distance(self, front_objectives: np.ndarray) -> list[float]:
        """Calculate crowding distance for a front."""
        n = len(front_objectives)
        if n <= self._MIN_FRONT_SIZE:
            return [float("inf")] * n

        distances = [0.0] * n
        n_obj = front_objectives.shape[1]

        for m in range(n_obj):
            sorted_indices = np.argsort(front_objectives[:, m])
            distances[sorted_indices[0]] = float("inf")
            distances[sorted_indices[-1]] = float("inf")

            obj_range = (
                front_objectives[sorted_indices[-1], m] - front_objectives[sorted_indices[0], m]
            )
            if obj_range == 0:
                continue

            for i in range(1, n - 1):
                distances[sorted_indices[i]] += (
                    front_objectives[sorted_indices[i + 1], m]
                    - front_objectives[sorted_indices[i - 1], m]
                ) / obj_range

        return distances


class NSGA3Selector(NSGA2Selector):
    """NSGA-III selection with reference points.

    Requires pymoo. Falls back to NSGA-II if unavailable.
    Extends NSGA2Selector to reuse non-dominated sorting.
    """

    def __init__(self, n_objectives: int = 4, n_partitions: int = 12) -> None:
        """Initialize selector.

        Args:
            n_objectives: Number of objectives.
            n_partitions: Number of reference point partitions.
        """
        super().__init__(n_objectives)
        self.n_partitions = n_partitions
        self._pymoo_available = self._check_pymoo()

    def _check_pymoo(self) -> bool:
        """Check if pymoo is available."""
        try:
            importlib.import_module("pymoo.util.ref_dirs")
        except ImportError:
            logger.warning("pymoo not available, falling back to NSGA-II")
            return False
        else:
            return True

    def select(
        self,
        population: list[ParetoPoint],
        n_select: int,
    ) -> SelectionResult:
        """Select using NSGA-III (or fallback to NSGA-II)."""
        if not self._pymoo_available:
            return super().select(population, n_select)

        try:
            return self._pymoo_select(population, n_select)
        except Exception:
            logger.exception("NSGA-III selection failed, falling back to NSGA-II")
            return super().select(population, n_select)

    def _pymoo_select(
        self,
        population: list[ParetoPoint],
        n_select: int,
    ) -> SelectionResult:
        """Use pymoo for NSGA-III selection."""
        ref_module = importlib.import_module("pymoo.util.ref_dirs")
        get_reference_directions = ref_module.get_reference_directions

        scores = [p.scores for p in population]
        arr = scores_to_array(scores)

        # Generate reference directions
        ref_dirs = get_reference_directions(
            "das-dennis",
            self.n_objectives,
            n_partitions=self.n_partitions,
        )

        # Use non-dominated sorting (reuse NSGA-II implementation)
        fronts = self._fast_non_dominated_sort(arr)

        selected: list[int] = []
        for front in fronts:
            if len(selected) + len(front) <= n_select:
                selected.extend(front)
            else:
                # Use reference point association for final front
                needed = n_select - len(selected)
                front_arr = arr[front]

                # Normalize objectives
                ideal = np.min(front_arr, axis=0)
                nadir = np.max(front_arr, axis=0)
                nadir = np.where(nadir == ideal, ideal + 1e-6, nadir)
                normalized = (front_arr - ideal) / (nadir - ideal)

                # Associate with reference points
                distances = np.array(
                    [
                        [np.linalg.norm(normalized[i] - ref_dirs[j]) for j in range(len(ref_dirs))]
                        for i in range(len(front))
                    ]
                )
                closest_ref = np.argmin(distances, axis=1)

                # Select diverse points
                ref_counts: dict[int, int] = {}
                selected_from_front: list[int] = []

                indices_by_ref: dict[int, list[tuple[int, float]]] = {}
                for i, ref_idx in enumerate(closest_ref):
                    if ref_idx not in indices_by_ref:
                        indices_by_ref[ref_idx] = []
                    indices_by_ref[ref_idx].append((i, distances[i, ref_idx]))

                while len(selected_from_front) < needed and indices_by_ref:
                    # Find reference point with minimum count
                    min_count = min(ref_counts.get(r, 0) for r in indices_by_ref)
                    candidates = [r for r in indices_by_ref if ref_counts.get(r, 0) == min_count]

                    ref = secrets.SystemRandom().choice(candidates)
                    # Select closest to this reference point
                    indices_by_ref[ref].sort(key=lambda x: x[1])
                    idx, _ = indices_by_ref[ref].pop(0)
                    selected_from_front.append(front[idx])
                    ref_counts[ref] = ref_counts.get(ref, 0) + 1

                    if not indices_by_ref[ref]:
                        del indices_by_ref[ref]

                selected.extend(selected_from_front)
                break

        return SelectionResult(
            selected_indices=selected,
            reference_points=ref_dirs.tolist() if self._pymoo_available else None,
        )


def get_selector(algorithm: str = "nsga2", n_objectives: int = 4) -> NSGA2Selector | NSGA3Selector:
    """Factory function to get selector by name.

    Args:
        algorithm: "nsga2" or "nsga3"
        n_objectives: Number of objectives

    Returns:
        Selector instance
    """
    if algorithm == "nsga3":
        return NSGA3Selector(n_objectives=n_objectives)
    return NSGA2Selector(n_objectives=n_objectives)
