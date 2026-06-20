"""Configuration helpers for the AI Program Status Copilot."""

from __future__ import annotations

import os


DEFAULT_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def get_openai_api_key() -> str:
    """Read the OpenAI API key from the process environment."""
    return os.getenv("OPENAI_API_KEY", "").strip()
