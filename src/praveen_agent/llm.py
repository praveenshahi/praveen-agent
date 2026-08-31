"""Model router + provider adapters.

All providers implement `Provider.generate(messages)` returning a string.
The default `mock` provider is deterministic and network-free; it echoes
the retrieved context so tests can assert grounding without real API calls.

Real providers (Claude, OpenAI, Gemini) are wired via httpx to the
official REST endpoints. They fail fast with a clear error if no key is
set — the router will fall back to `mock` in that case.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Callable, Literal

import httpx


Role = Literal["system", "user", "assistant"]


@dataclass
class Message:
    role: Role
    content: str


class Provider:
    name: str = "base"

    def generate(self, messages: list[Message]) -> str:  # pragma: no cover
        raise NotImplementedError


class MockProvider(Provider):
    """Deterministic provider. Emits a structured summary of the prompt so
    tests can verify that retrieval context flowed into generation."""

    name = "mock"

    def generate(self, messages: list[Message]) -> str:
        user_last = next((m for m in reversed(messages) if m.role == "user"), None)
        system = next((m for m in messages if m.role == "system"), None)
        parts = ["[mock-provider response]"]
        if system:
            parts.append(f"system_len={len(system.content)}")
        if user_last:
            parts.append("user:")
            parts.append(user_last.content.strip()[:2000])
        return "\n".join(parts)


class ClaudeProvider(Provider):
    name = "claude"

    def __init__(self, api_key: str, model: str = "claude-sonnet-5") -> None:
        self.api_key = api_key
        self.model = model

    def generate(self, messages: list[Message]) -> str:
        sys_msgs = [m.content for m in messages if m.role == "system"]
        turns = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
        payload: dict = {
            "model": self.model,
            "max_tokens": 1024,
            "messages": turns,
        }
        if sys_msgs:
            payload["system"] = "\n\n".join(sys_msgs)
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
            timeout=60,
        )
        r.raise_for_status()
        body = r.json()
        return "".join(block.get("text", "") for block in body.get("content", []) if block.get("type") == "text")


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-5") -> None:
        self.api_key = api_key
        self.model = model

    def generate(self, messages: list[Message]) -> str:
        r = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
            },
            timeout=60,
        )
        r.raise_for_status()
        body = r.json()
        return body["choices"][0]["message"]["content"]


class OpenRouterProvider(Provider):
    """OpenRouter — OpenAI-compatible chat completions on a different host.

    Model naming follows OpenRouter conventions (e.g. "anthropic/claude-sonnet-4",
    "openai/gpt-5-mini", "google/gemini-2.5-flash"). Set the model via
    PRAVEEN_AGENT_SIMPLE_MODEL / PRAVEEN_AGENT_STRONG_MODEL.
    """

    name = "openrouter"

    def __init__(
        self,
        api_key: str,
        model: str = "anthropic/claude-sonnet-4",
        referer: str = "https://amoris.in",
        title: str = "Praveen Agent",
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.referer = referer
        self.title = title

    def generate(self, messages: list[Message]) -> str:
        r = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": self.referer,
                "X-Title": self.title,
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
            },
            timeout=60,
        )
        r.raise_for_status()
        body = r.json()
        return body["choices"][0]["message"]["content"]


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    def generate(self, messages: list[Message]) -> str:
        sys_msgs = [m.content for m in messages if m.role == "system"]
        contents = []
        for m in messages:
            if m.role == "system":
                continue
            contents.append({
                "role": "user" if m.role == "user" else "model",
                "parts": [{"text": m.content}],
            })
        payload: dict = {"contents": contents}
        if sys_msgs:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(sys_msgs)}]}
        r = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            params={"key": self.api_key},
            headers={"content-type": "application/json"},
            json=payload,
            timeout=60,
        )
        r.raise_for_status()
        body = r.json()
        cands = body.get("candidates") or []
        if not cands:
            return ""
        return "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))


_BUILDERS: dict[str, Callable[[str, str | None], Provider]] = {
    "mock": lambda key, model: MockProvider(),
    "claude": lambda key, model: ClaudeProvider(key, model or "claude-sonnet-5"),
    "openai": lambda key, model: OpenAIProvider(key, model or "gpt-5"),
    "gemini": lambda key, model: GeminiProvider(key, model or "gemini-2.5-flash"),
    "openrouter": lambda key, model: OpenRouterProvider(key, model or "anthropic/claude-sonnet-4"),
}


def _resolve_key(provider: str) -> str | None:
    env_key = {
        "claude": "ANTHROPIC_API_KEY",
        "openai": "OPENAI_API_KEY",
        "gemini": "GOOGLE_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
    }.get(provider)
    return os.getenv(env_key) if env_key else None


def build_provider(name: str, model: str | None = None) -> Provider:
    """Build a provider, falling back to mock if the key is missing."""
    name = name.lower()
    if name == "mock":
        return MockProvider()
    key = _resolve_key(name)
    if not key:
        return MockProvider()
    builder = _BUILDERS.get(name)
    if not builder:
        return MockProvider()
    return builder(key, model)


class Router:
    """Two-tier router: simple questions → cheap model; fit → strong model.

    Kept intentionally trivial. Sophistication only when usage justifies it.
    """

    def __init__(self, simple: Provider, strong: Provider) -> None:
        self.simple = simple
        self.strong = strong

    def pick(self, intent: str) -> Provider:
        return self.strong if intent == "fit" else self.simple


def build_router_from_env() -> Router:
    from .config import Settings
    s = Settings.from_env()
    return Router(
        simple=build_provider(s.simple_provider, s.simple_model),
        strong=build_provider(s.strong_provider, s.strong_model),
    )
