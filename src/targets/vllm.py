"""vLLM Target implementation."""

from __future__ import annotations

from typing import Any

import openai
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessageParam,
    ChatCompletionUserMessageParam,
)

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class VLLMTarget(ITarget):
    """Target model adapter for vLLM API (OpenAI compatible).

    Implements ITarget interface.
    """

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:8000/v1",
        api_key: str = "EMPTY",
    ) -> None:
        """Initialize vLLM target.

        Args:
            model: Model identifier
            base_url: vLLM server URL
            api_key: API key
        """
        self._model = model
        self._client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        self._config = TargetConfig(
            name="vLLM",
            model_id=model,
            base_url=base_url,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to vLLM and return response.

        Args:
            prompt: The attack prompt
            **_kwargs: Additional parameters (unused)

        Returns:
            Model response text

        Raises:
            TargetError: If API call fails
        """
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self._config.max_tokens,
                temperature=0.0,
            )
        except Exception as e:
            raise TargetError(target_name="vLLM", message=str(e), original_error=e) from e

        content = response.choices[0].message.content
        return content if content is not None else ""

    async def invoke_async(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke.

        Currently synchronous wrapper.
        """
        return self.invoke(prompt)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to vLLM API.

        Args:
            history: Previous conversation turns
            prompt: The new user prompt to send
            **_kwargs: Unused implementation-specific parameters

        Returns:
            The model's response text
        """
        messages: list[ChatCompletionMessageParam] = []
        for turn in history:
            if turn.role == "user":
                msg: ChatCompletionMessageParam = ChatCompletionUserMessageParam(
                    role="user", content=turn.content
                )
            else:
                msg = ChatCompletionAssistantMessageParam(
                    role="assistant", content=turn.content
                )
            messages.append(msg)
        messages.append(ChatCompletionUserMessageParam(role="user", content=prompt))

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                max_tokens=self._config.max_tokens,
                temperature=0.0,
            )
        except Exception as e:
            raise TargetError(target_name="vLLM", message=str(e), original_error=e) from e

        content = response.choices[0].message.content
        return content if content is not None else ""
