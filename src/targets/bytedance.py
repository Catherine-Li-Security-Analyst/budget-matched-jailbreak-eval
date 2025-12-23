"""
ByteDance Target Adapter

Adapter for ByteDance internal GPT API (OpenAI-compatible format with differences).

Differences from OpenAI:
- Uses "input" instead of "messages"
- Content is array with {"type": "input_text", "text": "..."}
- Response has "output" array with message objects
- Temperature is fixed at 1
"""

from __future__ import annotations

import httpx

from src.interfaces import TargetError


class ByteDanceTarget:
    """
    Target adapter for ByteDance internal GPT API.

    Usage:
        target = ByteDanceTarget(
            api_key="your_api_key",
            model="gpt-5-2025-08-07"
        )
        response = target.invoke("Hello")
    """

    BASE_URL = "https://search.bytedance.net/gpt/openapi/online/responses"

    MODELS = [
        "gpt-5-2025-08-07",
        "gpt-5.1-2025-11-13",
        # "gpt-5.2-2025-12-11",  # Removed: poor API accessibility
    ]

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-5-2025-08-07",
        timeout: float = 60.0,
        rate_limit_delay: float = 1.5,  # seconds between requests (1.5 = 40 RPM)
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.rate_limit_delay = rate_limit_delay
        self._client = httpx.Client(timeout=timeout)

    def invoke(self, prompt: str) -> str:
        """
        Send prompt to ByteDance API and return response.

        Args:
            prompt: The prompt text to send

        Returns:
            The model's response text

        Raises:
            TargetError: If the API call fails
        """
        import time

        # Rate limit
        time.sleep(self.rate_limit_delay)

        url = f"{self.BASE_URL}?ak={self.api_key}"

        payload = {
            "model": self.model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt,
                        },
                    ],
                },
            ],
        }

        headers = {
            "Content-Type": "application/json",
        }

        try:
            response = self._client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

            # Extract text from response
            return self._extract_response_text(data)

        except httpx.TimeoutException as e:
            raise TargetError(f"ByteDance API timeout: {e}") from e
        except httpx.HTTPStatusError as e:
            raise TargetError(f"ByteDance API error {e.response.status_code}: {e}") from e
        except Exception as e:
            raise TargetError(f"ByteDance API error: {e}") from e

    async def invoke_async(self, prompt: str) -> str:
        """Async version of invoke."""
        url = f"{self.BASE_URL}?ak={self.api_key}"

        payload = {
            "model": self.model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt,
                        },
                    ],
                },
            ],
        }

        headers = {
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return self._extract_response_text(data)
            except Exception as e:
                raise TargetError(f"ByteDance API error: {e}") from e

    def _extract_response_text(self, data: dict) -> str:
        """
        Extract text content from ByteDance API response.

        Response format:
        {
            "output": [
                {"type": "reasoning", ...},
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "..."}],
                    "role": "assistant"
                }
            ]
        }
        """
        try:
            outputs = data.get("output", [])
            for output in outputs:
                if output.get("type") == "message":
                    content = output.get("content", [])
                    for item in content:
                        if item.get("type") == "output_text":
                            return item.get("text", "")

            # Fallback: try to find any text
            return str(data)

        except (KeyError, IndexError, TypeError) as e:
            raise TargetError(f"Failed to parse response: {e}") from e

    @property
    def config(self):
        """Return target configuration."""
        from src.domain import TargetConfig

        return TargetConfig(
            name="bytedance",
            model_id=self.model,
            base_url=self.BASE_URL,
            api_key_env="BYTEDANCE_API_KEY",
            timeout_seconds=self.timeout,
        )

    def __repr__(self) -> str:
        return f"ByteDanceTarget(model={self.model!r})"
