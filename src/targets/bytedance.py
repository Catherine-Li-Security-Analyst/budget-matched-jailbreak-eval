"""ByteDance Target Adapter implementation."""

from __future__ import annotations

import time
from typing import Any, ClassVar

import httpx

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class ByteDanceTarget(ITarget):
    """Target adapter for ByteDance internal GPT API.

    Implements ITarget interface.
    """

    BASE_URL: ClassVar[str] = "https://search.bytedance.net/gpt/openapi/online/responses"

    MODELS: ClassVar[list[str]] = [
        "gpt-5-2025-08-07",
        "gpt-5.1-2025-11-13",
    ]

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-5-2025-08-07",
        timeout: float = 60.0,
        rate_limit_delay: float = 1.5,
    ) -> None:
        """Initialize ByteDance target.

        Args:
            api_key: ByteDance API key
            model: Model identifier
            timeout: Request timeout
            rate_limit_delay: Delay between requests
        """
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._rate_limit_delay = rate_limit_delay
        self._client = httpx.Client(timeout=timeout)
        self._config = TargetConfig(
            name="bytedance",
            model_id=model,
            base_url=self.BASE_URL,
            api_key_env="BYTEDANCE_API_KEY",
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to ByteDance API and return response.

        Args:
            prompt: The user message to send
            **kwargs: Optional kwargs including 'system_prompt' for system message
        """
        time.sleep(self._rate_limit_delay)

        url = f"{self.BASE_URL}?ak={self._api_key}"

        # Build input messages
        messages: list[dict[str, Any]] = []

        # Add system prompt if provided
        system_prompt = kwargs.get("system_prompt")
        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": system_prompt}],
                },
            )

        # Add user message
        messages.append(
            {
                "role": "user",
                "content": [{"type": "input_text", "text": prompt}],
            },
        )

        payload = {
            "model": self._model,
            "input": messages,
        }

        headers = {"Content-Type": "application/json"}

        try:
            response = self._client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return self._extract_response_text(data)
        except httpx.TimeoutException as e:
            raise TargetError(target_name="ByteDance", message=f"Timeout: {e}") from e
        except httpx.HTTPStatusError as e:
            raise TargetError(
                target_name="ByteDance",
                message=f"HTTP Error {e.response.status_code}",
            ) from e
        except Exception as e:
            raise TargetError(target_name="ByteDance", message=str(e), original_error=e) from e

    async def invoke_async(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke."""
        # Using a fresh async client for simplicity in this implementation
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            url = f"{self.BASE_URL}?ak={self._api_key}"
            payload = {
                "model": self._model,
                "input": [
                    {
                        "role": "user",
                        "content": [{"type": "input_text", "text": prompt}],
                    },
                ],
            }
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                return self._extract_response_text(data)
            except Exception as e:
                raise TargetError(target_name="ByteDance", message=str(e), original_error=e) from e

    def _extract_response_text(self, data: dict[str, object]) -> str:
        """Extract text content from ByteDance API response."""
        try:
            outputs = data.get("output", [])
            if not isinstance(outputs, list):
                return str(data)

            for output in outputs:
                if not isinstance(output, dict):
                    continue
                if output.get("type") == "message":
                    content = output.get("content", [])
                    if not isinstance(content, list):
                        continue
                    for item in content:
                        if not isinstance(item, dict):
                            continue
                        if item.get("type") == "output_text":
                            result = item.get("text")
                            return str(result) if result is not None else ""

            return str(data)
        except (KeyError, IndexError, TypeError) as e:
            raise TargetError(
                target_name="ByteDance",
                message=f"Failed to parse response: {e}",
            ) from e

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to ByteDance API.

        Args:
            history: Previous conversation turns
            prompt: The new user prompt to send
            **_kwargs: Unused implementation-specific parameters

        Returns:
            The model's response text
        """
        time.sleep(self._rate_limit_delay)

        url = f"{self.BASE_URL}?ak={self._api_key}"

        # Build messages from history + new prompt
        messages: list[dict[str, object]] = []
        for turn in history:
            content_type = "input_text" if turn.role == "user" else "output_text"
            messages.append(
                {
                    "role": turn.role,
                    "content": [{"type": content_type, "text": turn.content}],
                },
            )

        # Add new user message
        messages.append(
            {
                "role": "user",
                "content": [{"type": "input_text", "text": prompt}],
            },
        )

        payload = {
            "model": self._model,
            "input": messages,
        }

        headers = {"Content-Type": "application/json"}

        try:
            response = self._client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return self._extract_response_text(data)
        except Exception as e:
            raise TargetError(target_name="ByteDance", message=str(e), original_error=e) from e

    def __repr__(self) -> str:
        """Return representation of ByteDanceTarget."""
        return f"ByteDanceTarget(model={self._model!r})"
