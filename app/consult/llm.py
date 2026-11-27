"""Minimal OpenAI-compatible chat client with key rotation.

Configured only from the environment (never sent to the browser, never logged):
    LLM_BASE_URL   e.g. https://api.deepseek.com  or any OpenAI-compatible gateway
    LLM_MODEL      e.g. deepseek-chat
    LLM_API_KEYS   comma-separated; tried in order, the next one on auth/limit/server errors
    LLM_MAX_KEY_TRIES  keys tried per call (default 2), so one call costs at most TRIES x TIMEOUT seconds
"""

import os

import httpx

RETRY_STATUS = {401, 402, 403, 408, 409, 429, 500, 502, 503, 504}
TIMEOUT = 20   # seconds per request


class LLMError(RuntimeError):
    pass


def configured() -> bool:
    return bool(os.environ.get("LLM_BASE_URL") and os.environ.get("LLM_MODEL") and os.environ.get("LLM_API_KEYS"))


def chat(messages: list[dict], tools: list[dict] | None = None, max_tokens: int = 900, temperature: float = 0.4) -> dict:
    """One completion; returns the assistant message dict. Raises LLMError when every key failed."""
    if not configured():
        raise LLMError("LLM belum dikonfigurasi")
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    keys = [k.strip() for k in os.environ["LLM_API_KEYS"].split(",") if k.strip()]
    keys = keys[:max(1, int(os.environ.get("LLM_MAX_KEY_TRIES") or 2))]
    body = {"model": os.environ["LLM_MODEL"], "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if tools:
        body["tools"] = tools
    last = "tidak ada key"
    for i, key in enumerate(keys):
        try:
            r = httpx.post(f"{base}/chat/completions", json=body, timeout=TIMEOUT,
                           headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        except httpx.HTTPError as e:
            last = f"key {i + 1}: {type(e).__name__}"           # never include the key itself
            continue
        if r.status_code in RETRY_STATUS:
            last = f"key {i + 1}: HTTP {r.status_code}"
            continue
        if r.status_code != 200:
            raise LLMError(f"HTTP {r.status_code}")
        try:
            return r.json()["choices"][0]["message"]
        except (KeyError, IndexError, ValueError):
            raise LLMError("jawaban model tidak terbaca")
    raise LLMError(last)
