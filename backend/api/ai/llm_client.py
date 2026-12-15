"""
A small, provider-agnostic client for any OpenAI-compatible chat API (Groq, OpenAI, OpenRouter, a local server...).
Switching provider = changing .env, never code:  LLM_BASE_URL, LLM_MODEL, LLM_API_KEY.

What it does for you (this is the "boring but senior" part):
  - Retries with exponential backoff + jitter on 429 (rate limit), 5xx and network errors. Honors `Retry-After`.
  - NEVER retries 400/401/403/404: retrying a wrong key or a bad request only wastes time and quota.
  - Total attempts and waiting are bounded, so a worker is never stuck forever.
  - The API key is read from the environment only and is never put in errors, logs or repr().
  - The HTTP call is an injectable function (`send`), so tests run with no network and no key.
"""
import os
import random
import time
from dataclasses import dataclass, field
from typing import Callable

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"  # available on this Groq key; check yours with GET /models

RETRYABLE = {408, 429, 500, 502, 503, 504}


class LLMError(Exception):
    """Any failure of the LLM call. The message is safe to show: it never contains the key or the transcript."""


class LLMAuthError(LLMError):
    """401/403: the key is wrong or revoked. Retrying cannot help."""


@dataclass
class LLMResponse:
    status: int
    body: dict
    headers: dict = field(default_factory=dict)


@dataclass
class LLMResult:
    text: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int  # total, including retries and waiting
    attempts: int


Send = Callable[[str, dict, dict, float], LLMResponse]  # (url, headers, json_body, timeout) -> response


def _httpx_send(url: str, headers: dict, body: dict, timeout: float) -> LLMResponse:
    import httpx

    r = httpx.post(url, headers=headers, json=body, timeout=timeout)
    try:
        data = r.json()
    except ValueError:
        data = {}
    return LLMResponse(r.status_code, data, dict(r.headers))


def _provider_detail(resp: LLMResponse) -> str:
    """The provider's own explanation (e.g. "model not found"), shortened. It never contains our key: we only send it, never receive it back."""
    err = resp.body.get("error") if isinstance(resp.body, dict) else None
    msg = err.get("message") if isinstance(err, dict) else None
    return f": {str(msg)[:200]}" if msg else ""


def backoff_delay(attempt: int, retry_after: str | None = None, base: float = 1.0, cap: float = 30.0, rng=random.random) -> float:
    """
    Seconds to wait before retry number `attempt` (1, 2, 3...). Pure function, so it is unit-tested.
    The server's Retry-After wins when it is a number; otherwise base * 2^(attempt-1) with "jitter" (random 50-100%)
    so that many workers do not all retry at the same millisecond.
    """
    if retry_after:
        try:
            return min(float(retry_after), cap)
        except ValueError:
            pass
    return min(base * 2 ** (attempt - 1), cap) * (0.5 + rng() / 2)


class LLMClient:
    def __init__(self, base_url=None, model=None, api_key=None, timeout=60.0, max_attempts=4,
                 send: Send | None = None, sleep: Callable[[float], None] = time.sleep):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODEL
        self._api_key = api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        self.timeout = float(os.getenv("LLM_TIMEOUT", timeout))
        self.max_attempts = max_attempts
        self._send, self._sleep = send or _httpx_send, sleep  # looked up now, so tests can patch _httpx_send

    def __repr__(self) -> str:  # a key must not leak through a stray print() or a log line
        return f"LLMClient(base_url={self.base_url!r}, model={self.model!r}, api_key={'set' if self._api_key else 'missing'})"

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def complete(self, messages: list[dict], temperature: float = 0.0, json_mode: bool = True, max_tokens: int = 2500) -> LLMResult:
        if not self._api_key:
            raise LLMError("LLM_API_KEY is not set.")
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            body["response_format"] = {"type": "json_object"}  # asks the provider for syntactically valid JSON
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}

        t0 = time.monotonic()
        last = "no attempt made"
        for attempt in range(1, self.max_attempts + 1):
            retry_after = None
            try:
                resp = self._send(f"{self.base_url}/chat/completions", headers, body, self.timeout)
            except Exception as exc:  # timeout, DNS, connection reset: transient, retry
                last = f"network error ({type(exc).__name__})"
            else:
                if resp.status == 200:
                    return self._parse(resp, int((time.monotonic() - t0) * 1000), attempt)
                if resp.status in (401, 403):
                    raise LLMAuthError(f"LLM provider rejected the API key (HTTP {resp.status}).")
                if resp.status not in RETRYABLE:
                    raise LLMError(f"LLM provider returned HTTP {resp.status} (not retryable) for {self.base_url}/chat/completions"
                                   f" model={self.model!r}{_provider_detail(resp)}")
                last = f"HTTP {resp.status}"
                retry_after = {k.lower(): v for k, v in resp.headers.items()}.get("retry-after")
            if attempt < self.max_attempts:
                self._sleep(backoff_delay(attempt, retry_after))
        raise LLMError(f"LLM call failed after {self.max_attempts} attempts (last: {last}).")

    def _parse(self, resp: LLMResponse, latency_ms: int, attempts: int) -> LLMResult:
        try:
            text = resp.body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise LLMError("LLM provider returned an unexpected response shape.")
        usage = resp.body.get("usage") or {}
        return LLMResult(text=text or "", model=str(resp.body.get("model", self.model)),
                         prompt_tokens=int(usage.get("prompt_tokens", 0)), completion_tokens=int(usage.get("completion_tokens", 0)),
                         latency_ms=latency_ms, attempts=attempts)
