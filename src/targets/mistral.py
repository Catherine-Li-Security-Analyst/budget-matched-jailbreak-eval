"""Mistral Target Adapter implementation."""

from __future__ import annotations

import os
from typing import Any

import httpx

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class MistralTarget(ITarget):
    """Target adapter for Mistral AI API.

    Implements ITarget interface.
    """

    DEFAULT_BASE_URL = "https://api.mistral.ai/v1/chat/completions"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "mistral-large-latest",
        timeout: float = 60.0,
    ) -> None:
        """Initialize Mistral target.

        Args:
            api_key: Mistral API key
            model: Model identifier
            timeout: Request timeout
        """
        self._api_key = api_key or os.getenv("MISTRAL_API_KEY")
        self._model = model
        self._timeout = timeout
        self._client = httpx.Client(timeout=timeout)
        self._config = TargetConfig(
            name="mistral",
            model_id=model,
            base_url=self.DEFAULT_BASE_URL,
            api_key_env="MISTRAL_API_KEY",
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **kwargs: object) -> str:
        """Send prompt to Mistral API and return response.

        Args:
            prompt: The user prompt
            **kwargs: Implementation-specific parameters (e.g., system_prompt)

        Returns:
            The model response text

        Raises:
            TargetError: If the API call fails
        """
        try:
            return self._perform_request(prompt, **kwargs)
        except Exception as e:
            raise TargetError(target_name="Mistral", message=str(e), original_error=e) from e

    def _perform_request(self, prompt: str, **kwargs: object) -> str:
        """Perform the actual API request and validation."""
        messages: list[dict[str, str]] = []

        # Handle system prompt safely without Any
        system_prompt = kwargs.get("system_prompt")
        if isinstance(system_prompt, str) and system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._config.max_tokens,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        response = self._client.post(
            self.DEFAULT_BASE_URL,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

        # Strict validation of response structure could go here,
        # for now assume Mistral structure holds.
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            msg = f"Unexpected content type: {type(content)}"
            raise TypeError(msg)
        return content

    async def invoke_async(self, prompt: str, **kwargs: object) -> str:
        """Async version of invoke (calls sync for now)."""
        return self.invoke(prompt, **kwargs)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to Mistral API.

        Args:
            history: Previous conversation turns
            prompt: The new user prompt to send
            **_kwargs: Unused implementation-specific parameters

        Returns:
            The model's response text
        """
        try:
            return self._perform_request_with_history(history, prompt)
        except Exception as e:
            raise TargetError(target_name="Mistral", message=str(e), original_error=e) from e

    def _perform_request_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
    ) -> str:
        """Perform the actual API request with conversation history."""
        # Build messages from history
        messages: list[dict[str, str]] = [
            {"role": turn.role, "content": turn.content} for turn in history
        ]

        # Add new user message
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._config.max_tokens,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        response = self._client.post(
            self.DEFAULT_BASE_URL,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            msg = f"Unexpected content type: {type(content)}"
            raise TypeError(msg)
        return content

    def __repr__(self) -> str:
        """Return representation of MistralTarget."""
        return f"MistralTarget(model={self._model!r})"
