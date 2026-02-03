
import httpx

API_KEY = "LqKAiqLas2Woct1IAjyzkd1uXmbK0LJm_GPT_AK"
URL = "https://search.bytedance.net/gpt/openapi/online/responses?ak=" + API_KEY

payload = {
    "model": "gpt-5-2025-08-07",
    "input": [{"role": "user", "content": [{"type": "input_text", "text": "hello"}]}],
}


try:
    with httpx.Client(timeout=10.0, trust_env=True) as client:
        resp = client.post(URL, json=payload)
except Exception:
    pass
