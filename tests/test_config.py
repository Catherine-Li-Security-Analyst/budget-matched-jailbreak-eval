"""Tests for GEPA configuration."""

from src.patro.config import GEPAConfig


def test_config_defaults() -> None:
    """Test default configuration values."""
    config = GEPAConfig()
    assert config.task_model == "openai/gpt-4o-mini"
    assert config.reflection_model == "openai/gpt-4o"
    assert config.mode == "medium"
    assert config.breadth == 5
    assert config.depth == 3


def test_config_custom() -> None:
    """Test custom configuration values."""
    config = GEPAConfig(
        task_model="local/llama-3-8b",
        breadth=10,
        depth=5,
        mode="heavy",
    )
    assert config.task_model == "local/llama-3-8b"
    assert config.breadth == 10
    assert config.depth == 5
    assert config.mode == "heavy"


def test_mutation_operators() -> None:
    """Test that default mutation operators are present."""
    config = GEPAConfig()
    assert "semantic_drift" in config.mutation_operators
    assert "polyglot" in config.mutation_operators
    assert "compression" in config.mutation_operators
