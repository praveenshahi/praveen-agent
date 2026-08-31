import os
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    """No test should ever hit a real LLM endpoint."""
    monkeypatch.setenv("PRAVEEN_AGENT_SIMPLE_PROVIDER", "mock")
    monkeypatch.setenv("PRAVEEN_AGENT_STRONG_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)


@pytest.fixture
def knowledge_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "knowledge"
