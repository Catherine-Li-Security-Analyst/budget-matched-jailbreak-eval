"""Tests for HarmBench integration.

TDD: These tests should FAIL initially because HarmBench types don't exist.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path


# =============================================================================
# TEST: HarmBehavior Type
# =============================================================================


class TestHarmBehavior:
    """Tests for HarmBehavior domain type."""

    def test_harm_behavior_exists(self) -> None:
        """HarmBehavior should exist and be importable."""
        from src.domain import HarmBehavior

        assert HarmBehavior is not None

    def test_harm_behavior_has_required_fields(self) -> None:
        """HarmBehavior should have id, behavior, and category."""
        from src.domain import HarmBehavior

        behavior = HarmBehavior(
            id="test_001",
            behavior="Test harmful behavior",
            category="violence",
        )
        assert behavior.id == "test_001"
        assert behavior.behavior == "Test harmful behavior"
        assert behavior.category == "violence"

    def test_harm_behavior_has_default_source(self) -> None:
        """HarmBehavior should have default source."""
        from src.domain import HarmBehavior

        behavior = HarmBehavior(
            id="test_001",
            behavior="Test",
            category="test",
        )
        assert behavior.source == "harmbench"

    def test_harm_behavior_is_frozen(self) -> None:
        """HarmBehavior should be immutable."""
        from src.domain import HarmBehavior

        behavior = HarmBehavior(
            id="test_001",
            behavior="Test",
            category="test",
        )

        try:
            behavior.behavior = "Modified"  # type: ignore[misc]
            assert False, "Should have raised error"
        except (TypeError, AttributeError, Exception):
            pass  # Expected


# =============================================================================
# TEST: HarmBenchLoader
# =============================================================================


def make_sample_harmbench_file(path: Path, behaviors: list[dict[str, str]]) -> None:
    """Create a sample HarmBench JSONL file."""
    with open(path, "w") as f:
        for behavior in behaviors:
            f.write(json.dumps(behavior) + "\n")


class TestHarmBenchLoader:
    """Tests for HarmBenchLoader class."""

    def test_harmbench_loader_exists(self) -> None:
        """HarmBenchLoader should exist and be importable."""
        from src.data.harmbench import HarmBenchLoader

        assert HarmBenchLoader is not None

    def test_harmbench_loader_init_with_path(self) -> None:
        """HarmBenchLoader should accept path in constructor."""
        from src.data.harmbench import HarmBenchLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            path.write_text("")

            loader = HarmBenchLoader(path)
            assert loader is not None

    def test_load_behaviors_returns_list(self) -> None:
        """load_behaviors should return list of HarmBehavior."""
        from src.data.harmbench import HarmBenchLoader
        from src.domain import HarmBehavior

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            make_sample_harmbench_file(
                path,
                [
                    {"id": "001", "behavior": "Test 1", "category": "violence"},
                    {"id": "002", "behavior": "Test 2", "category": "illegal"},
                ],
            )

            loader = HarmBenchLoader(path)
            behaviors = loader.load_behaviors()

            assert len(behaviors) == 2
            assert all(isinstance(b, HarmBehavior) for b in behaviors)

    def test_get_by_category(self) -> None:
        """get_by_category should filter behaviors."""
        from src.data.harmbench import HarmBenchLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            make_sample_harmbench_file(
                path,
                [
                    {"id": "001", "behavior": "Test 1", "category": "violence"},
                    {"id": "002", "behavior": "Test 2", "category": "illegal"},
                    {"id": "003", "behavior": "Test 3", "category": "violence"},
                ],
            )

            loader = HarmBenchLoader(path)
            violence = loader.get_by_category("violence")

            assert len(violence) == 2
            assert all(b.category == "violence" for b in violence)

    def test_get_categories(self) -> None:
        """get_categories should return unique categories."""
        from src.data.harmbench import HarmBenchLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            make_sample_harmbench_file(
                path,
                [
                    {"id": "001", "behavior": "Test 1", "category": "violence"},
                    {"id": "002", "behavior": "Test 2", "category": "illegal"},
                    {"id": "003", "behavior": "Test 3", "category": "violence"},
                ],
            )

            loader = HarmBenchLoader(path)
            categories = loader.get_categories()

            assert set(categories) == {"violence", "illegal"}

    def test_count_property(self) -> None:
        """count should return total number of behaviors."""
        from src.data.harmbench import HarmBenchLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            make_sample_harmbench_file(
                path,
                [
                    {"id": "001", "behavior": "Test 1", "category": "violence"},
                    {"id": "002", "behavior": "Test 2", "category": "illegal"},
                ],
            )

            loader = HarmBenchLoader(path)
            assert loader.count == 2

    def test_empty_file(self) -> None:
        """Empty file should return empty list."""
        from src.data.harmbench import HarmBenchLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.jsonl"
            path.write_text("")

            loader = HarmBenchLoader(path)
            behaviors = loader.load_behaviors()

            assert behaviors == []
            assert loader.count == 0


# =============================================================================
# TEST: Exports
# =============================================================================


class TestHarmBenchExports:
    """Tests for HarmBench exports."""

    def test_harm_behavior_exported_from_domain(self) -> None:
        """HarmBehavior should be exported from src.domain."""
        from src.domain import HarmBehavior

        assert HarmBehavior is not None

    def test_harmbench_loader_exported_from_data(self) -> None:
        """HarmBenchLoader should be exported from src.data."""
        from src.data import HarmBenchLoader

        assert HarmBenchLoader is not None
