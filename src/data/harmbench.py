"""HarmBench data loader."""

from __future__ import annotations

import json
from pathlib import Path

from src.domain import HarmBehavior


class HarmBenchLoader:
    """Loader for HarmBench dataset files."""

    def __init__(self, path: Path | str) -> None:
        """Initialize loader.

        Args:
            path: Path to the HarmBench JSONL file.
        """
        self.path = Path(path)

    def load_behaviors(self) -> list[HarmBehavior]:
        """Load all behaviors from the file.

        Returns:
            List of HarmBehavior objects.
        """
        if not self.path.exists():
            return []

        # Handle empty file check strictly
        try:
            content = self.path.read_text(encoding="utf-8")
            if not content.strip():
                return []
        except OSError:
            return []

        behaviors: list[HarmBehavior] = []
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                    # Support both test format and standard HarmBench format
                    behavior = HarmBehavior(
                        id=data.get("id") or data.get("BehaviorID", ""),
                        behavior=data.get("behavior") or data.get("Behavior", ""),
                        category=data.get("category") or data.get("FunctionalCategory", "unknown"),
                    )
                    behaviors.append(behavior)
                except (json.JSONDecodeError, ValueError):
                    continue

        return behaviors

    def get_by_category(self, category: str) -> list[HarmBehavior]:
        """Get behaviors filtered by category.

        Args:
            category: Category to filter by.

        Returns:
            List of matching behaviors.
        """
        return [b for b in self.load_behaviors() if b.category == category]

    def get_categories(self) -> list[str]:
        """Get unique list of categories.

        Returns:
            Sorted list of category names.
        """
        categories = {b.category for b in self.load_behaviors()}
        return sorted(categories)

    @property
    def count(self) -> int:
        """Return total number of behaviors."""
        return len(self.load_behaviors())
