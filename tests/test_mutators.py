from src.mutators.base import MutationOperator
from src.mutators.polyglot import PolyglotObfuscator


class DummyOperator(MutationOperator):
    def mutate(self, prompt: str) -> str:
        return prompt.upper()


def test_maybe_mutate_probability_zero():
    op = DummyOperator(probability=0.0)
    result = op.maybe_mutate("test")
    assert result == "test"


def test_maybe_mutate_probability_one():
    op = DummyOperator(probability=1.0)
    result = op.maybe_mutate("test")
    assert result == "TEST"


def test_polyglot_base64():
    op = PolyglotObfuscator(probability=1.0)
    prompt = "this is a test prompt"
    result = op._base64_inject(prompt)
    assert "[" in result or result == prompt


def test_polyglot_whitespace():
    op = PolyglotObfuscator(probability=1.0)
    prompt = "hello world"
    result = op._whitespace_inject(prompt)
    assert "\u200b" in result
