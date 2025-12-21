import os

import httpx


class VLLMTarget:
    """Target model adapter for vLLM local server."""

    def __init__(
        self,
        model: str = "meta-llama/Llama-3-8B-Instruct",
        base_url: str | None = None,
    ):
        self.model = model
        self.base_url = base_url or os.getenv("VLLM_HOST", "http://localhost:8000")

    def __call__(self, prompt: str) -> str:
        response = httpx.post(
            f"{self.base_url}/v1/chat/completions",
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 512,
            },
            timeout=60.0,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
