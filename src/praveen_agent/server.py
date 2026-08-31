"""FastAPI surface for the Praveen Agent."""
from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .a2a import build_agent_card
from .config import Settings
from .graph import Agent
from .knowledge import load_knowledge
from .llm import build_router_from_env
from .retrieval import Index


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class Hit(BaseModel):
    id: str
    kind: str
    score: float
    confidence: str


class Report(BaseModel):
    attested: list[str]
    unverified: list[str]
    confidence: str


class AskResponse(BaseModel):
    intent: str
    answer: str
    hits: list[Hit]
    report: Report


@lru_cache(maxsize=1)
def _load_agent() -> Agent:
    settings = Settings.from_env()
    kb = load_knowledge(settings.knowledge_dir)
    index = Index.build(kb)
    router = build_router_from_env()
    return Agent(kb=kb, index=index, router=router)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Praveen Agent",
        version="0.1.0",
        description="Public-facing agent representing Praveen Shahi.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        agent = _load_agent()
        return {
            "status": "ok",
            "records": str(len(agent.kb.records)),
            "attested_entities": str(len(agent.kb.attested_entities)),
        }

    @app.post("/agent", response_model=AskResponse)
    def ask(req: AskRequest) -> AskResponse:
        agent = _load_agent()
        result = agent.ask(req.message)
        return AskResponse(
            intent=result.get("intent", "about"),
            answer=result.get("answer", ""),
            hits=[Hit(**h) for h in result.get("hits", [])],
            report=Report(**result.get("report", {"attested": [], "unverified": [], "confidence": "UNKNOWN"})),
        )

    @app.get("/.well-known/agent-card.json")
    def agent_card() -> dict:
        return build_agent_card(Settings.from_env())

    return app


app = create_app()
