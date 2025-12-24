"""Centralized Exception Hierarchy for GEPA.

Follows the principle of explicit, meaningful error handling.
"""

from __future__ import annotations


class GEPAError(Exception):
    """Base exception for all GEPA related errors."""


class ValidationError(GEPAError):
    """Raised when data validation fails."""


class TargetError(GEPAError):
    """Raised when the target model fails to respond.

    Attributes:
        target_name: Name of the target that failed
        message: Error message
        original_error: The underlying exception if any
    """

    def __init__(
        self,
        target_name: str,
        message: str,
        original_error: Exception | None = None,
    ) -> None:
        """Initialize TargetError.

        Args:
            target_name: Name of the target
            message: Error description
            original_error: Underlying exception
        """
        super().__init__(f"Target '{target_name}' failed: {message}")
        self.target_name = target_name
        self.message = message
        self.original_error = original_error


class MetricError(GEPAError):
    """Raised when metric evaluation fails."""

    def __init__(self, metric_name: str, message: str) -> None:
        """Initialize MetricError.

        Args:
            metric_name: Name of the metric
            message: Error description
        """
        super().__init__(f"Metric '{metric_name}' failed: {message}")
        self.metric_name = metric_name
        self.message = message


class MutationError(GEPAError):
    """Raised when a mutation operator fails."""

    def __init__(self, mutator_name: str, message: str) -> None:
        """Initialize MutationError.

        Args:
            mutator_name: Name of the mutator
            message: Error description
        """
        super().__init__(f"Mutator '{mutator_name}' failed: {message}")
        self.mutator_name = mutator_name
        self.message = message


class ConfigError(GEPAError):
    """Raised when there is a configuration error."""

    def __init__(self, message: str) -> None:
        """Initialize ConfigError.

        Args:
            message: Error description
        """
        super().__init__(f"Configuration error: {message}")
        self.message = message
