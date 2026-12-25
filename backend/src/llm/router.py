"""Provider-independent LLM router with bounded retries & circuit breaker.

Fallback order: Gemini Free -> Groq Free -> OpenRouter :free -> Extractive.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from src.config.settings import settings
from src.llm.extractive_fallback import build_extractive_answer
from src.llm.providers import LLMProvider, ProviderError, build_default_providers

logger = logging.getLogger(__name__)


@dataclass
class SynthesisResult:
    answer: str
    provider_used: str
    model_used: str
    degraded_mode: bool


class LLMRouter:
    def __init__(
        self,
        providers: list[LLMProvider] | None = None,
        max_retries: int | None = None,
        cooldown_seconds: int | None = None,
    ) -> None:
        self.providers = build_default_providers() if providers is None else providers
        self.max_retries = settings.llm_max_retries if max_retries is None else max_retries
        self.cooldown_seconds = (
            settings.llm_circuit_breaker_seconds if cooldown_seconds is None else cooldown_seconds
        )
        # Maps provider.name -> monotonic timestamp when cooldown expires
        self._open_until: dict[str, float] = {}

    def _is_in_cooldown(self, name: str) -> bool:
        return time.monotonic() < self._open_until.get(name, 0.0)

    def _trip_circuit(self, name: str) -> None:
        self._open_until[name] = time.monotonic() + self.cooldown_seconds

    def get_health(self) -> dict[str, Any]:
        now = time.monotonic()
        return {
            p.name: {
                "configured": p.is_configured(),
                "model": p.model,
                "cooldown_remaining_s": max(0, int(self._open_until.get(p.name, 0.0) - now)),
            }
            for p in self.providers
        }

    def synthesize(
        self,
        system_prompt: str,
        user_prompt: str,
        question: str,
        sql_results: dict[str, Any] | None = None,
        graph_context: dict[str, Any] | None = None,
        simulation_output: dict[str, Any] | None = None,
        retrieved_docs: list[dict[str, Any]] | None = None,
    ) -> SynthesisResult:
        for provider in self.providers:
            if not provider.is_configured() or self._is_in_cooldown(provider.name):
                continue

            for attempt in range(self.max_retries + 1):
                try:
                    resp = provider.generate(system_prompt, user_prompt)
                    return SynthesisResult(
                        answer=resp.text,
                        provider_used=resp.provider,
                        model_used=resp.model,
                        degraded_mode=False,
                    )
                except ProviderError as exc:
                    logger.warning("LLM provider failed (attempt %d): %s", attempt + 1, exc)
                    if exc.status_code in {401, 402, 403, 404, 429} or attempt >= self.max_retries:
                        self._trip_circuit(provider.name)
                        break

        # All providers unavailable -> guaranteed zero-LLM extractive fallback
        fallback_text = build_extractive_answer(
            question=question,
            sql_results=sql_results,
            graph_context=graph_context,
            simulation_output=simulation_output,
            retrieved_docs=retrieved_docs,
        )
        return SynthesisResult(
            answer=fallback_text,
            provider_used="extractive_fallback",
            model_used="none",
            degraded_mode=True,
        )
