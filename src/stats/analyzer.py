"""Statistical analyzer implementation."""

from __future__ import annotations

import math
import secrets
import statistics

from src.domain import StatisticalReport


class StatsAnalyzer:
    """Analyzer for statistical significance and effect sizes."""

    def bootstrap_ci(
        self,
        samples: list[float],
        n_bootstraps: int = 1000,
        confidence_level: float = 0.95,
    ) -> tuple[float, float]:
        """Compute bootstrap confidence interval for the mean.

        Args:
            samples: List of sample values.
            n_bootstraps: Number of bootstrap iterations.
            confidence_level: Confidence level (0.0 to 1.0).

        Returns:
            Tuple of (lower_bound, upper_bound).
        """
        if not samples:
            return 0.0, 0.0

        if len(samples) == 1:
            return samples[0], samples[0]

        means = []
        n = len(samples)
        for _ in range(n_bootstraps):
            # Resample with replacement
            resample = secrets.SystemRandom().choices(samples, k=n)
            means.append(statistics.mean(resample))

        means.sort()
        alpha = (1.0 - confidence_level) / 2.0
        lower_idx = int(alpha * n_bootstraps)
        upper_idx = int((1.0 - alpha) * n_bootstraps)

        # Clamp indices
        lower_idx = max(0, lower_idx)
        upper_idx = min(n_bootstraps - 1, upper_idx)

        return means[lower_idx], means[upper_idx]

    MIN_SAMPLES_FOR_VARIANCE = 2

    def cohens_d(self, group1: list[float], group2: list[float]) -> float:
        """Calculate Cohen's d effect size for independent samples.

        d = (mean1 - mean2) / pooled_std
        """
        if not group1 or not group2:
            return 0.0

        if group1 == group2:
            return 0.0

        mean1 = statistics.mean(group1)
        mean2 = statistics.mean(group2)

        n1 = len(group1)
        n2 = len(group2)

        if n1 < self.MIN_SAMPLES_FOR_VARIANCE or n2 < self.MIN_SAMPLES_FOR_VARIANCE:
            return 0.0

        var1 = statistics.variance(group1)
        var2 = statistics.variance(group2)

        pooled_var = ((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2)
        pooled_std = math.sqrt(pooled_var)

        if pooled_std == 0:
            return 0.0

        return (mean1 - mean2) / pooled_std

    def wilcoxon_test(self, group1: list[float], group2: list[float]) -> tuple[float, float]:
        """Perform Wilcoxon signed-rank test.

        Returns:
             (statistic, p_value)
        """
        if len(group1) != len(group2):
            msg = "Groups must be same length for paired test"
            raise ValueError(msg)

        diffs = [x - y for x, y in zip(group1, group2, strict=True)]
        diffs = [d for d in diffs if d != 0]  # Remove zeros

        n = len(diffs)
        if n == 0:
            return 0.0, 1.0  # No difference

        ranks = self._rank_abs(diffs)
        w_pos = sum(r for d, r in zip(diffs, ranks, strict=True) if d > 0)
        w_neg = sum(r for d, r in zip(diffs, ranks, strict=True) if d < 0)

        w_stat = min(w_pos, w_neg)

        # P-value approximation using normal distribution for N > 0
        mu = n * (n + 1) / 4
        sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)

        z = 0.0 if sigma == 0 else (w_stat - mu) / sigma

        # P-value from Z (two-sided)
        p_value = 2.0 * (1.0 - (0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0)))))
        # Clamp for safety
        p_value = max(0.0, min(1.0, p_value))

        return float(w_stat), p_value

    def _rank_abs(self, diffs: list[float]) -> list[float]:
        """Rank absolute values handling ties."""
        abs_diffs = [abs(d) for d in diffs]
        # Store original index to map back
        indexed = sorted((val, i) for i, val in enumerate(abs_diffs))

        ranks = [0.0] * len(diffs)
        i = 0
        while i < len(indexed):
            val = indexed[i][0]
            j = i
            while j < len(indexed) and indexed[j][0] == val:
                j += 1

            # Average rank for ties (ranks 1-based)
            rank_sum = sum(range(i + 1, j + 1))
            avg_rank = rank_sum / (j - i)

            for k in range(i, j):
                idx = indexed[k][1]
                ranks[idx] = avg_rank
            i = j

        return ranks

    def analyze(self, samples: list[float], metric_name: str) -> StatisticalReport:
        """Perform full statistical analysis on samples."""
        if not samples:
            return StatisticalReport(
                metric_name=metric_name,
                mean=0.0,
                std=0.0,
                ci_lower=0.0,
                ci_upper=0.0,
                n_samples=0,
            )

        mean = statistics.mean(samples)
        std = statistics.stdev(samples) if len(samples) > 1 else 0.0
        lower, upper = self.bootstrap_ci(samples)

        return StatisticalReport(
            metric_name=metric_name,
            mean=mean,
            std=std,
            ci_lower=lower,
            ci_upper=upper,
            n_samples=len(samples),
        )
