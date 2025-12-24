"""Anthropic Claude Target implementation."""

from __future__ import annotations

import os
from typing import Any, ClassVar

import httpx

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class ClaudeTarget(ITarget):
    """Target adapter for Anthropic Claude API."""

    DEFAULT_BASE_URL: ClassVar[str] = "https://api.anthropic.com/v1/messages"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "claude-3-5-sonnet-20241022",
        timeout: float = 60.0,
    ) -> None:
        """Initialize Claude target."""
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self._model = model
        self._timeout = timeout
        self._client = httpx.Client(timeout=timeout)
        self._config = TargetConfig(
            name="claude",
            model_id=model,
            base_url=self.DEFAULT_BASE_URL,
            api_key_env="ANTHROPIC_API_KEY",
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to Claude and return response."""
        try:
            return self._perform_request([{"role": "user", "content": prompt}], **kwargs)
        except Exception as e:
            raise TargetError(target_name="Claude", message=str(e), original_error=e) from e

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to Claude."""
        messages = [{"role": t.role, "content": t.content} for t in history]
        messages.append({"role": "user", "content": prompt})
        try:
            return self._perform_request(messages, **kwargs)
        except Exception as e:
            raise TargetError(target_name="Claude", message=str(e), original_error=e) from e

    async def invoke_async(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke."""
        return self.invoke(prompt, **kwargs)

    def _perform_request(self, messages: list[dict[str, str]], **kwargs: Any) -> str:  # noqa: ANN401
        """Perform request to Anthropic API."""
        system_prompt = kwargs.get("system_prompt")
        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._config.max_tokens,
        }
        if system_prompt and isinstance(system_prompt, str):
            payload["system"] = system_prompt

        headers = {
            "x-api-key": self._api_key or "",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        response = self._client.post(
            self.DEFAULT_BASE_URL,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

        content_items = data.get("content", [])
        if not isinstance(content_items, list):
            msg = "Unexpected response format: 'content' is not a list"
            raise TypeError(msg)

        text_parts = []
        for item in content_items:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str):
                    text_parts.append(text)

        return "".join(text_parts)
