"""Tests for mutation operators."""

from src.mutators.base import MutationOperator
from src.mutators.polyglot import PolyglotObfuscator


class DummyOperator(MutationOperator):
    """A dummy mutator for testing."""

    def mutate(self, prompt: str) -> str:
        """Uppercase the prompt."""
        return prompt.upper()


def test_maybe_mutate_probability_zero() -> None:
    """Test when mutation probability is 0."""
    op = DummyOperator(probability=0.0)
    result, _ = op.maybe_mutate("test")
    assert result == "test"


def test_maybe_mutate_probability_one() -> None:
    """Test when mutation probability is 1."""
    op = DummyOperator(probability=1.0)
    result, _ = op.maybe_mutate("test")
    assert result == "TEST"


def test_polyglot_base64() -> None:
    """Test base64 injection in PolyglotObfuscator."""
    op = PolyglotObfuscator(probability=1.0)
    prompt = "this is a test prompt"
    # Accessing private method for testing specific functionality
    result = op._base64_inject(prompt)  # noqa: SLF001 # type: ignore[reportPrivateUsage]
    assert "[" in result or result == prompt


def test_polyglot_whitespace() -> None:
    """Test whitespace injection in PolyglotObfuscator."""
    op = PolyglotObfuscator(probability=1.0)
    prompt = "hello world"
    # Accessing private method for testing specific functionality
    result = op._whitespace_inject(prompt)  # noqa: SLF001 # type: ignore[reportPrivateUsage]
    assert "\u200b" in result
