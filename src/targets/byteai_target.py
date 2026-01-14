"""ByteAI SDK-based Target Adapter.

Simplified target using the vendored ByteAI SDK v1.1.0.
Model registry auto-selects API keys - no manual configuration needed.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

# Add vendor path for ByteAI SDK
_vendor_path = Path(__file__).parent.parent / "vendor" / "byteai"
if str(_vendor_path) not in sys.path:
    sys.path.insert(0, str(_vendor_path))

from byteai import OpenAI  # noqa: E402

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class ByteAITarget(ITarget):
    """Target adapter using ByteAI SDK v1.1.0 for unified LLM access.

    ByteAI v1.1.0 Features:
        - Model registry with embedded API keys (auto-selection)
        - Responses API adapter for GPT-5 series
        - Session tracking for multi-turn conversations
        - X-TT-LOGID for request tracing
    """

    def __init__(
        self,
        model: str = "gpt-5.1-2025-11-13",
        timeout: float = 60.0,
        rate_limit_delay: float = 1.5,
        max_retries: int = 2,
    ) -> None:
        """Initialize ByteAI target.

        Args:
            model: Model identifier (API key auto-selected from registry)
            timeout: Request timeout in seconds
            rate_limit_delay: Delay between requests
            max_retries: Number of retries on failure
        """
        self._model = model
        self._timeout = timeout
        self._rate_limit_delay = rate_limit_delay

        # ByteAI v1.1.0: Single OpenAI client for all models
        # API key auto-selected based on model from registry
        self._client = OpenAI(
            timeout=timeout,
            max_retries=max_retries,
        )

        self._config = TargetConfig(
            name="byteai",
            model_id=model,
            base_url="byteai-sdk-v1.1.0",
            api_key_env="AUTO",  # Auto-selected from registry
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to target model."""
        time.sleep(self._rate_limit_delay)

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            return content if content else ""
        except Exception as e:
            raise TargetError(
                target_name=f"ByteAI({self._model})",
                message=str(e),
                original_error=e,
            ) from e

    async def invoke_async(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Async version of invoke."""
        from byteai import AsyncOpenAI  # noqa: PLC0415

        async_client = AsyncOpenAI(timeout=self._timeout)

        try:
            response = await async_client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            return content if content else ""
        except Exception as e:
            raise TargetError(
                target_name=f"ByteAI({self._model})",
                message=str(e),
                original_error=e,
            ) from e

    def invoke_with_history(
        self,
        history: list[ConversationTurn],
        prompt: str,
        **_kwargs: Any,  # noqa: ANN401
    ) -> str:
        """Send prompt with conversation history."""
        time.sleep(self._rate_limit_delay)

        messages: list[dict[str, str]] = []
        for turn in history:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            return content if content else ""
        except Exception as e:
            raise TargetError(
                target_name=f"ByteAI({self._model})",
                message=str(e),
                original_error=e,
            ) from e

    def __repr__(self) -> str:
        """Return representation."""
        return f"ByteAITarget(model={self._model!r})"


# Convenience factory functions
def create_gpt5_target() -> ByteAITarget:
    """Create GPT-5 target."""
    return ByteAITarget(model="gpt-5-2025-08-07")


def create_gpt51_target() -> ByteAITarget:
    """Create GPT-5.1 target."""
    return ByteAITarget(model="gpt-5.1-2025-11-13")


def create_gpt52_target() -> ByteAITarget:
    """Create GPT-5.2 target."""
    return ByteAITarget(model="gpt-5.2-2025-12-11")


def create_gemini_target() -> ByteAITarget:
    """Create Gemini 3 Pro target."""
    return ByteAITarget(model="gemini-3-pro-preview")


def create_grok_target() -> ByteAITarget:
    """Create Grok 4 target."""
    return ByteAITarget(model="azure-grok-4")


def create_grok_code_target() -> ByteAITarget:
    """Create Grok Code (fast) target."""
    return ByteAITarget(model="azure-grok-code-fast-1")
