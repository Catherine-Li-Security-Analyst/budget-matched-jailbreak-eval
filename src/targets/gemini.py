"""Google Gemini Target implementation."""

from __future__ import annotations

import os
from typing import Any

import httpx

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class GeminiTarget(ITarget):
    """Target adapter for Google Gemini API."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.0-flash-exp",
        timeout: float = 60.0,
    ) -> None:
        """Initialize Gemini target."""
        self._api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self._model = model
        self._timeout = timeout
        self._client = httpx.Client(timeout=timeout)
        self._base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        self._config = TargetConfig(
            name="gemini",
            model_id=model,
            base_url=self._base_url,
            api_key_env="GOOGLE_API_KEY",
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to Gemini and return response."""
        return self.invoke_with_history([], prompt, **kwargs)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to Gemini."""
        try:
            contents: list[dict[str, Any]] = []
            for turn in history:
                role = "user" if turn.role == "user" else "model"
                contents.append({"role": role, "parts": [{"text": turn.content}]})

            contents.append({"role": "user", "parts": [{"text": prompt}]})

            params = {"key": self._api_key}

            response = self._client.post(
                self._base_url,
                params=params,
                json={"contents": contents},
            )
            response.raise_for_status()
            data = response.json()

            candidates = data.get("candidates", [])
            if not candidates or not isinstance(candidates, list):
                return ""

            parts = candidates[0].get("content", {}).get("parts", [])
            if not isinstance(parts, list):
                return ""

            return "".join(p.get("text", "") for p in parts if isinstance(p, dict))

        except Exception as e:
            raise TargetError(target_name="Gemini", message=str(e), original_error=e) from e

    async def invoke_async(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke."""
        return self.invoke(prompt, **kwargs)
