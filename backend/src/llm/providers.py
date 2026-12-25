"""Thin, provider-independent wrappers for free cloud LLM APIs.

Supported providers (in fallback order):
  1. Gemini API (Google AI Studio Free Tier) via `google-genai`
  2. Groq Cloud (Free Tier) via OpenAI-compatible HTTP endpoint
  3. OpenRouter (`:free` models) via OpenAI-compatible HTTP endpoint

Mistral is intentionally excluded (free mode includes no API usage / HTTP 402).
API keys are never logged or included in exception messages.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import httpx

from src.config.settings import settings


class ProviderError(RuntimeError):
    """Raised when a provider fails, times out, or hits rate limits."""

    def __init__(self, provider: str, status_code: int | None, message: str) -> None:
        self.provider = provider
        self.status_code = status_code
        super().__init__(f"[{provider}] {message}")


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str


class LLMProvider(Protocol):
    name: str
    model: str

    def is_configured(self) -> bool: ...

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse: ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: int | None = None) -> None:
        self.api_key = settings.gemini_api_key if api_key is None else api_key
        self.model = model or settings.gemini_model
        self.timeout = timeout or settings.llm_timeout_seconds

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self.is_configured():
            raise ProviderError(self.name, None, "API key not configured.")
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.api_key)
            resp = client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                ),
            )
            text = (resp.text or "").strip()
            if not text:
                raise ProviderError(self.name, None, "Empty response text.")
            return LLMResponse(text=text, provider=self.name, model=self.model)
        except ProviderError:
            raise
        except Exception as exc:
            code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            msg = str(exc)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg.upper():
                code = 429
            raise ProviderError(self.name, code, f"Request failed ({type(exc).__name__}).") from exc


class OpenAICompatibleProvider:
    """Shared HTTP wrapper for Groq and OpenRouter."""

    def __init__(
        self,
        name: str,
        endpoint: str,
        api_key: str,
        model: str,
        timeout: int | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.name = name
        self.endpoint = endpoint
        self.api_key = api_key
        self.model = model
        self.timeout = timeout or settings.llm_timeout_seconds
        self.extra_headers = extra_headers or {}

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self.is_configured():
            raise ProviderError(self.name, None, "API key not configured.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(self.endpoint, headers=headers, json=payload)
            if resp.status_code != 200:
                raise ProviderError(self.name, resp.status_code, f"HTTP {resp.status_code}")
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            if not text:
                raise ProviderError(self.name, 200, "Empty completion content.")
            return LLMResponse(text=text, provider=self.name, model=self.model)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(self.name, None, f"Request failed ({type(exc).__name__}).") from exc


def build_default_providers() -> list[LLMProvider]:
    return [
        GeminiProvider(),
        OpenAICompatibleProvider(
            name="groq",
            endpoint="https://api.groq.com/openai/v1/chat/completions",
            api_key=settings.groq_api_key,
            model=settings.groq_model,
        ),
        OpenAICompatibleProvider(
            name="openrouter",
            endpoint="https://openrouter.ai/api/v1/chat/completions",
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            extra_headers={
                "HTTP-Referer": "https://seatlogic.local",
                "X-Title": "SeatLogic",
            },
        ),
    ]
