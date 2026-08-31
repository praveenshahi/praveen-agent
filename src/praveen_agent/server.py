"""FastAPI surface for the Praveen Agent.

Endpoints:

- ``GET  /``                          Human-crawlable landing (JSON-LD).
- ``GET  /health``                    Liveness + record counts.
- ``POST /agent``                     Simple REST for humans.
- ``POST /a2a``                       A2A JSON-RPC 2.0 endpoint.
- ``GET  /.well-known/agent-card.json`` A2A discovery.
- ``GET  /robots.txt``                AI-crawler-friendly directives.
- ``GET  /llms.txt``                  llmstxt.org directory.
- ``GET  /sitemap.xml``               Sitemap.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from . import a2a as a2a_mod
from . import seo as seo_mod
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
    return Agent(kb=kb, index=Index.build(kb), router=build_router_from_env())


@lru_cache(maxsize=1)
def _task_store() -> a2a_mod.InMemoryTaskStore:
    return a2a_mod.InMemoryTaskStore()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Praveen Shahi Agent",
        version="0.1.0",
        description="Public-facing A2A agent representing Praveen Shahi and Amoris.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/", response_class=HTMLResponse)
    def landing() -> HTMLResponse:
        return HTMLResponse(seo_mod.landing_html(Settings.from_env()))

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

    @app.post("/a2a")
    async def a2a_rpc(request: Request) -> JSONResponse:
        try:
            body: Any = await request.json()
        except Exception:  # noqa: BLE001
            return JSONResponse(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
                status_code=200,
            )
        if not isinstance(body, dict):
            return JSONResponse(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}},
                status_code=200,
            )
        agent = _load_agent()
        settings = Settings.from_env()
        response = a2a_mod.dispatch(
            body,
            ask=agent.ask,
            store=_task_store(),
            settings=settings,
        )
        return JSONResponse(response)

    @app.get("/.well-known/agent-card.json")
    def agent_card() -> dict:
        return a2a_mod.build_agent_card(Settings.from_env())

    # Legacy path some A2A clients probe (agent.json instead of agent-card.json).
    @app.get("/.well-known/agent.json")
    def agent_card_legacy() -> dict:
        return a2a_mod.build_agent_card(Settings.from_env())

    @app.get("/robots.txt", response_class=PlainTextResponse)
    def robots() -> PlainTextResponse:
        return PlainTextResponse(seo_mod.robots_txt(Settings.from_env()))

    @app.get("/llms.txt", response_class=PlainTextResponse)
    def llms() -> PlainTextResponse:
        return PlainTextResponse(seo_mod.llms_txt(Settings.from_env()))

    @app.get("/sitemap.xml")
    def sitemap() -> Response:
        return Response(seo_mod.sitemap_xml(Settings.from_env()), media_type="application/xml")

    return app


app = create_app()
