import os

import httpx

API_KEY = "LqKAiqLas2Woct1IAjyzkd1uXmbK0LJm_GPT_AK"
URL = "https://search.bytedance.net/gpt/openapi/online/responses?ak=" + API_KEY

payload = {
    "model": "gpt-5-2025-08-07",
    "input": [{"role": "user", "content": [{"type": "input_text", "text": "hello"}]}],
}

print(f"Testing connection to {URL}...")
print(f"Proxies: {os.environ.get('http_proxy')}, {os.environ.get('https_proxy')}")

try:
    with httpx.Client(timeout=10.0, trust_env=True) as client:
        resp = client.post(URL, json=payload)
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.text[:200]}")
except Exception as e:
    print(f"Error: {e}")
