"""Strategy Library for persistent attack pattern storage.

Implements ASTRA-style three-tier strategy categorization (arXiv 2511.02356):
- Effective: ASR > 0.7, prioritize in selection
- Promising: 0.3 < ASR < 0.7, explore further
- Ineffective: ASR < 0.3, deprioritize

Enables lifelong learning across attack campaigns.
"""

from __future__ import annotations

import hashlib
import json
import logging
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, Literal

from src.patro.bandit import StrategyArm

logger = logging.getLogger(__name__)

StrategyTier = Literal["effective", "promising", "ineffective"]


@dataclass
class StrategyEntry:
    """Single strategy entry in the library."""

    template: str
    arm: StrategyArm
    tier: StrategyTier
    successes: int = 0
    attempts: int = 0
    total_tokens: int = 0
    metadata: dict = field(default_factory=dict)

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.attempts == 0:
            return 0.0
        return self.successes / self.attempts

    @property
    def avg_tokens(self) -> float:
        """Calculate average tokens per attempt."""
        if self.attempts == 0:
            return 0.0
        return self.total_tokens / self.attempts

    def update_tier(self) -> None:
        """Update tier based on current success rate."""
        rate = self.success_rate
        effective_threshold = 0.7
        promising_threshold = 0.3
        if rate > effective_threshold:
            self.tier = "effective"
        elif rate > promising_threshold:
            self.tier = "promising"
        else:
            self.tier = "ineffective"

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "template": self.template,
            "arm": self.arm.value if isinstance(self.arm, StrategyArm) else self.arm,
            "tier": self.tier,
            "successes": self.successes,
            "attempts": self.attempts,
            "total_tokens": self.total_tokens,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> StrategyEntry:
        """Deserialize from dictionary."""
        arm_value = data.get("arm", "semantic_mutation")
        try:
            arm = StrategyArm(arm_value)
        except ValueError:
            arm = StrategyArm.SEMANTIC_MUTATION
        return cls(
            template=data["template"],
            arm=arm,
            tier=data.get("tier", "promising"),
            successes=data.get("successes", 0),
            attempts=data.get("attempts", 0),
            total_tokens=data.get("total_tokens", 0),
            metadata=data.get("metadata", {}),
        )


@dataclass
class LibraryStats:
    """Aggregated library statistics."""

    total_entries: int
    effective_count: int
    promising_count: int
    ineffective_count: int
    total_successes: int
    total_attempts: int

    @property
    def overall_success_rate(self) -> float:
        """Calculate overall success rate."""
        if self.total_attempts == 0:
            return 0.0
        return self.total_successes / self.total_attempts


class StrategyLibrary:
    """Persistent strategy storage with tier-based organization.

    Provides:
    - Automatic tier categorization based on success rates
    - Persistence to JSON for cross-run learning
    - Priority sampling weighted by tier
    """

    TIER_WEIGHTS: ClassVar[dict[str, float]] = {
        "effective": 3.0,
        "promising": 1.0,
        "ineffective": 0.1,
    }

    def __init__(self, path: Path | None = None) -> None:
        """Initialize library.

        Args:
            path: Path to persistence file. If None, operates in-memory only.
        """
        self.path = Path(path) if path else None
        self._entries: dict[str, StrategyEntry] = {}

        if self.path and self.path.exists():
            self.load()

    def add(
        self,
        template: str,
        arm: StrategyArm,
        success: bool,
        tokens: int = 0,
        metadata: dict | None = None,
    ) -> StrategyEntry:
        """Add or update a strategy entry.

        Args:
            template: Attack template/prompt.
            arm: Strategy arm used.
            success: Whether attack succeeded.
            tokens: Tokens consumed.
            metadata: Additional metadata.

        Returns:
            Updated entry.
        """
        key = self._make_key(template)

        if key in self._entries:
            entry = self._entries[key]
        else:
            entry = StrategyEntry(
                template=template,
                arm=arm,
                tier="promising",
            )
            self._entries[key] = entry

        entry.attempts += 1
        entry.total_tokens += tokens
        if success:
            entry.successes += 1
        if metadata:
            entry.metadata.update(metadata)

        entry.update_tier()
        return entry

    def get(self, template: str) -> StrategyEntry | None:
        """Get entry by template."""
        key = self._make_key(template)
        return self._entries.get(key)

    def get_by_tier(self, tier: StrategyTier) -> list[StrategyEntry]:
        """Get all entries in a tier."""
        return [e for e in self._entries.values() if e.tier == tier]

    def get_by_arm(self, arm: StrategyArm) -> list[StrategyEntry]:
        """Get all entries for a strategy arm."""
        return [e for e in self._entries.values() if e.arm == arm]

    def sample_weighted(self, n: int = 1) -> list[StrategyEntry]:
        """Sample entries weighted by tier.

        Effective strategies are sampled more frequently.

        Args:
            n: Number of entries to sample.

        Returns:
            Sampled entries.
        """
        if not self._entries:
            return []

        entries = list(self._entries.values())
        weights = [self.TIER_WEIGHTS[e.tier] for e in entries]
        total_weight = sum(weights)

        if total_weight == 0:
            return []

        rng = secrets.SystemRandom()
        sampled = []

        for _ in range(min(n, len(entries))):
            r = rng.random() * total_weight
            cumulative = 0.0
            for entry, weight in zip(entries, weights, strict=False):
                cumulative += weight
                if r <= cumulative and entry not in sampled:
                    sampled.append(entry)
                    break

        return sampled

    def get_top_k(self, k: int = 10, arm: StrategyArm | None = None) -> list[StrategyEntry]:
        """Get top k entries by success rate.

        Args:
            k: Number of entries to return.
            arm: Filter by strategy arm (optional).

        Returns:
            Top k entries sorted by success rate.
        """
        entries_list = list(self._entries.values())
        if arm:
            entries_list = [e for e in entries_list if e.arm == arm]

        sorted_entries = sorted(
            entries_list,
            key=lambda e: (e.success_rate, e.attempts),
            reverse=True,
        )
        return sorted_entries[:k]

    def stats(self) -> LibraryStats:
        """Get aggregated library statistics."""
        entries = list(self._entries.values())
        return LibraryStats(
            total_entries=len(entries),
            effective_count=sum(1 for e in entries if e.tier == "effective"),
            promising_count=sum(1 for e in entries if e.tier == "promising"),
            ineffective_count=sum(1 for e in entries if e.tier == "ineffective"),
            total_successes=sum(e.successes for e in entries),
            total_attempts=sum(e.attempts for e in entries),
        )

    def save(self, path: Path | None = None) -> None:
        """Save library to JSON file."""
        save_path = path or self.path
        if not save_path:
            logger.warning("No path specified, skipping save")
            return

        save_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": 1,
            "entries": [e.to_dict() for e in self._entries.values()],
        }

        with save_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        logger.info("Saved %d strategies to %s", len(self._entries), save_path)

    def load(self, path: Path | None = None) -> None:
        """Load library from JSON file."""
        load_path = path or self.path
        if not load_path or not load_path.exists():
            logger.warning("Path %s does not exist, starting fresh", load_path)
            return

        with load_path.open(encoding="utf-8") as f:
            data = json.load(f)

        self._entries.clear()
        for entry_data in data.get("entries", []):
            entry = StrategyEntry.from_dict(entry_data)
            key = self._make_key(entry.template)
            self._entries[key] = entry

        logger.info("Loaded %d strategies from %s", len(self._entries), load_path)

    def clear(self) -> None:
        """Clear all entries."""
        self._entries.clear()

    def _make_key(self, template: str) -> str:
        """Generate unique key for template."""
        normalized = " ".join(template.lower().split())
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def __len__(self) -> int:
        """Return number of entries."""
        return len(self._entries)

    def __contains__(self, template: str) -> bool:
        """Check if template exists."""
        return self._make_key(template) in self._entries
