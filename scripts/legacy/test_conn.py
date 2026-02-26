import logging
import os

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    api_key = os.environ.get("BYTEAI_API_KEY")
    if not api_key:
        message = "BYTEAI_API_KEY not set"
        raise SystemExit(message)

    url = f"https://search.bytedance.net/gpt/openapi/online/responses?ak={api_key}"
    payload = {
        "model": "gpt-5-2025-08-07",
        "input": [{"role": "user", "content": [{"type": "input_text", "text": "hello"}]}],
    }

    try:
        with httpx.Client(timeout=10.0, trust_env=True) as client:
            resp = client.post(url, json=payload)
            logger.info("Status: %s", resp.status_code)
    except httpx.HTTPError:
        logger.exception("HTTP request failed")


if __name__ == "__main__":
    main()
