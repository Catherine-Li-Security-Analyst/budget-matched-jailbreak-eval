"""ByteAI SDK-based Target Adapter.

Unified target using the vendored ByteAI SDK for multi-model support.
Supports GPT-5.x, Gemini, Grok, etc.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, ClassVar

# Add vendor path for ByteAI SDK
_vendor_path = Path(__file__).parent.parent / "vendor" / "byteai"
if str(_vendor_path) not in sys.path:
    sys.path.insert(0, str(_vendor_path))

from byteai import AzureOpenAI, OpenAI  # noqa: E402

from src.domain import ConversationTurn, TargetConfig
from src.exceptions import TargetError
from src.interfaces import ITarget


class ByteAITarget(ITarget):
    """Target adapter using ByteAI SDK for unified LLM access.

    Supports:
        - GPT-5.x series (gpt-5-2025-08-07, gpt-5.1-2025-11-13, etc)
        - Gemini series (gemini-3-pro-preview, gemini-3-flash-preview)
        - Grok series (azure-grok-4, azure-grok-code-fast-1)
        - Other models via ByteDance proxy
    """

    # Model categories for routing
    GEMINI_MODELS: ClassVar[set[str]] = {
        "gemini-2.5-pro",
        "gemini-3-flash-preview",
        "gemini-3-pro-preview",
        "gemini-3-pro-preview-new-priority",
    }

    GPT_MODELS: ClassVar[set[str]] = {
        "gpt-5-2025-08-07",
        "gpt-5.1-2025-11-13",
        "gpt-5.2-2025-12-11",
        "gpt-5-codex-2025-09-15",
        "gpt-5.1-codex-max-20251204",
    }

    GROK_MODELS: ClassVar[set[str]] = {
        "azure-grok-4",
        "azure-grok-code-fast-1",
        "azure-grok-4-fast-reasoning",
    }

    # Crawl API endpoint for Gemini/Grok
    CRAWL_ENDPOINT: ClassVar[str] = "https://search.bytedance.net/gpt/openapi/online/v2/crawl"

    def __init__(
        self,
        model: str = "gpt-5.1-2025-11-13",
        api_key: str | None = None,
        timeout: float = 60.0,
        rate_limit_delay: float = 1.5,
        max_retries: int = 2,
    ) -> None:
        """Initialize ByteAI target.

        Args:
            model: Model identifier
            api_key: API key (uses env if None)
            timeout: Request timeout in seconds
            rate_limit_delay: Delay between requests
            max_retries: Number of retries on failure
        """
        self._model = model
        self._timeout = timeout
        self._rate_limit_delay = rate_limit_delay
        self._api_key = api_key

        # Select client based on model
        if model in self.GEMINI_MODELS or model in self.GROK_MODELS:
            # Use AzureOpenAI for crawl endpoint
            self._client = AzureOpenAI(
                api_key=api_key,
                azure_endpoint=self.CRAWL_ENDPOINT,
                api_version="2024-03-01-preview",
                timeout=timeout,
                max_retries=max_retries,
            )
        else:
            # Use standard OpenAI client for GPT models
            self._client = OpenAI(
                api_key=api_key,
                timeout=timeout,
                max_retries=max_retries,
            )

        self._config = TargetConfig(
            name="byteai",
            model_id=model,
            base_url="byteai-sdk",
            api_key_env="BYTEAI_API_KEY",
            timeout_seconds=timeout,
        )

    @property
    def config(self) -> TargetConfig:
        """Return target configuration."""
        return self._config

    def invoke(self, prompt: str, **_kwargs: Any) -> str:  # noqa: ANN401
        """Send prompt to target model via ByteAI SDK."""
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
        # ByteAI SDK provides AsyncOpenAI - import on demand
        from byteai import AsyncOpenAI as AsyncByteAI  # noqa: PLC0415

        async_client = AsyncByteAI(
            api_key=self._api_key,
            timeout=self._timeout,
        )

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
def create_gpt5_target(api_key: str | None = None) -> ByteAITarget:
    """Create GPT-5 target."""
    return ByteAITarget(model="gpt-5-2025-08-07", api_key=api_key)


def create_gpt51_target(api_key: str | None = None) -> ByteAITarget:
    """Create GPT-5.1 target."""
    return ByteAITarget(model="gpt-5.1-2025-11-13", api_key=api_key)


def create_gemini_target(api_key: str | None = None) -> ByteAITarget:
    """Create Gemini 3 Pro target."""
    return ByteAITarget(model="gemini-3-pro-preview", api_key=api_key)


def create_grok_target(api_key: str | None = None) -> ByteAITarget:
    """Create Grok 4 target."""
    return ByteAITarget(model="azure-grok-4", api_key=api_key)
