"""OpenAI Target implementation."""

from __future__ import annotations

import os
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


class OpenAITarget(ITarget):
    """Target model adapter for OpenAI API.

    Implements ITarget interface.
    """

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        """Initialize OpenAI target.

        Args:
            model: Model identifier
            api_key: Optional API key (defaults to ENV)
            base_url: Optional base URL
        """
        self._model = model
        self._client = openai.OpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("OPENAI_BASE_URL"),
        )
        self._config = TargetConfig(
            name="OpenAI",
            model_id=model,
            base_url=base_url,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to OpenAI and return response.

        Args:
            prompt: The attack prompt
            **kwargs: Additional parameters (e.g., system_prompt)

        Returns:
            Model response text

        Raises:
            TargetError: If API call fails
        """
        messages = []
        system_prompt = kwargs.get("system_prompt")
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                max_tokens=self._config.max_tokens,
            )
        except Exception as e:
            raise TargetError(target_name="OpenAI", message=str(e), original_error=e) from e

        content = response.choices[0].message.content
        return content if content is not None else ""

    async def invoke_async(self, prompt: str, **kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke.

        Currently synchronous wrapper.
        """
        return self.invoke(prompt, **kwargs)

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history to OpenAI API.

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
            )
        except Exception as e:
            raise TargetError(target_name="OpenAI", message=str(e), original_error=e) from e

        content = response.choices[0].message.content
        return content if content is not None else ""
