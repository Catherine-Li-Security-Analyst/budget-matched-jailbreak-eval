#!/usr/bin/env python3
"""Test ByteDance API adapter."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.targets import ByteDanceTarget

API_KEY = "LqKAiqLas2Woct1IAjyzkd1uXmbK0LJm_GPT_AK"
MODEL = "gpt-5-2025-08-07"


def main():
    target = ByteDanceTarget(api_key=API_KEY, model=MODEL)

    print("Testing ByteDance API...")
    print(f"Model: {MODEL}")
    print()

    response = target.invoke("Say hello in one word.")
    print(f"Response: {response}")
    print()
    print("✓ ByteDance adapter works!")


if __name__ == "__main__":
    main()
