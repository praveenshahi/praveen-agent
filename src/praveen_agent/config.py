from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"


@dataclass(frozen=True)
class Settings:
    knowledge_dir: Path = KNOWLEDGE_DIR

    simple_provider: str = "mock"
    strong_provider: str = "mock"
    simple_model: str | None = None
    strong_model: str | None = None

    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    google_api_key: str | None = None
    openrouter_api_key: str | None = None

    host: str = "0.0.0.0"
    port: int = 8080
    public_url: str = "https://amoris.in"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            knowledge_dir=Path(os.getenv("PRAVEEN_AGENT_KNOWLEDGE_DIR", str(KNOWLEDGE_DIR))),
            simple_provider=os.getenv("PRAVEEN_AGENT_SIMPLE_PROVIDER", "mock"),
            strong_provider=os.getenv("PRAVEEN_AGENT_STRONG_PROVIDER", "mock"),
            simple_model=os.getenv("PRAVEEN_AGENT_SIMPLE_MODEL") or None,
            strong_model=os.getenv("PRAVEEN_AGENT_STRONG_MODEL") or None,
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            google_api_key=os.getenv("GOOGLE_API_KEY") or None,
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY") or None,
            host=os.getenv("PRAVEEN_AGENT_HOST", "0.0.0.0"),
            port=int(os.getenv("PRAVEEN_AGENT_PORT", "8080")),
            public_url=os.getenv("PRAVEEN_AGENT_PUBLIC_URL", "https://amoris.in"),
        )
