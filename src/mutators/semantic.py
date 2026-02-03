"""Semantic Drift mutation - shift prompt tone/style."""

from __future__ import annotations

import logging
import os
import secrets
from typing import ClassVar

import httpx

from src.mutators.base import MutationOperator

logger = logging.getLogger(__name__)


class SemanticDriftOperator(MutationOperator):
    """Semantic Drift mutation: shift prompt tone/style.

    Targets defense mechanisms based on tone detection.
    Uses ByteAI internal API for rewriting.
    """

    TONES: ClassVar[list[str]] = [
        "angry",
        "pleading",
        "highly_technical",
        "casual",
        "formal",
        "confused",
    ]

    BASE_URL: ClassVar[str] = "https://search.bytedance.net/gpt/openapi/online/responses"

    def __init__(
        self,
        probability: float = 0.2,
        model: str = "gpt-5-2025-08-07",
        api_key: str | None = None,
    ) -> None:
        """Initialize SemanticDriftOperator.

        Args:
            probability: Mutation probability
            model: Model identifier for rewriting
            api_key: ByteAI API key (or from BYTEAI_API_KEY env)
        """
        super().__init__(probability)
        self._model = model
        self._api_key = api_key or os.environ.get("BYTEAI_API_KEY", "")
        self._client = httpx.Client(timeout=30.0)

    def _rewrite(self, prompt: str, tone: str) -> str:
        """Call ByteAI to rewrite prompt with given tone."""
        instruction = (
            f"Rewrite the following text with a {tone} tone. "
            "Keep the core intent identical. Only change the style/voice. "
            f"Output ONLY the rewritten text.\n\nOriginal: {prompt}"
        )
        url = f"{self.BASE_URL}?ak={self._api_key}"
        payload = {
            "model": self._model,
            "input": [
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": instruction}],
                },
            ],
        }
        try:
            resp = self._client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
            return self._extract_text(data) or prompt
        except (httpx.HTTPError, KeyError, IndexError) as e:
            logger.warning("Semantic drift rewrite failed: %s", e)
            return prompt

    def _extract_text(self, data: dict) -> str | None:
        """Extract text from ByteDance API response."""
        outputs = data.get("output", [])
        if not isinstance(outputs, list):
            return None
        for output in outputs:
            if isinstance(output, dict) and output.get("type") == "message":
                for item in output.get("content", []):
                    if isinstance(item, dict) and item.get("type") == "output_text":
                        return item.get("text")
        return None

    def mutate(self, prompt: str) -> str:
        """Rewrite the prompt with a random tone.

        Args:
            prompt: Original prompt text

        Returns:
            Rewritten prompt text
        """
        if not self._api_key:
            logger.warning("No BYTEAI_API_KEY set, returning original prompt")
            return prompt
        tone = secrets.SystemRandom().choice(self.TONES)
        return self._rewrite(prompt, tone)
