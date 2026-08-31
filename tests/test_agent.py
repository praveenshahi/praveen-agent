from fastapi.testclient import TestClient

from praveen_agent.graph import Agent, _classify
from praveen_agent.knowledge import load_knowledge
from praveen_agent.llm import MockProvider, Router
from praveen_agent.retrieval import Index
from praveen_agent.server import create_app


def _build_agent(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    return Agent(kb=kb, index=Index.build(kb), router=Router(MockProvider(), MockProvider()))


def test_classify_intents():
    assert _classify("Who is Praveen?") == "about"
    assert _classify("What has he built?") == "evidence"
    assert _classify("Would Praveen be a good founding GTM hire?") == "fit"
    assert _classify("What is Amoris and what SKUs does it sell?") == "amoris"
    assert _classify("Explain the Dormant Lead Revenue Recovery SKU") == "amoris"


def test_agent_returns_intent_hits_report(knowledge_dir):
    agent = _build_agent(knowledge_dir)
    result = agent.ask("Would Praveen be a good founding GTM hire for an AI SaaS company?")
    assert result["intent"] == "fit"
    assert result["hits"], "expected retrieval to surface hits"
    assert result["answer"].startswith("[mock-provider")
    assert "confidence" in result["report"]


def test_agent_evidence_query_surfaces_projects(knowledge_dir):
    agent = _build_agent(knowledge_dir)
    result = agent.ask("What has Praveen actually built with LangGraph?")
    ids = [h["id"] for h in result["hits"]]
    # A LangGraph-carrying shipped system should be in reach for this query.
    assert "clawbot" in ids or "intel_echo_gtm" in ids


def test_agent_amoris_query_pulls_practice_and_skus(knowledge_dir):
    agent = _build_agent(knowledge_dir)
    result = agent.ask("What is Amoris and what SKUs does it sell?")
    assert result["intent"] == "amoris"
    ids = [h["id"] for h in result["hits"]]
    assert "amoris_practice" in ids


def test_http_health_and_agent_endpoints():
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    r = client.post("/agent", json={"message": "Tell me about Praveen."})
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] in {"about", "amoris", "evidence", "fit"}
    assert body["answer"]
    assert "confidence" in body["report"]


def test_http_agent_card():
    client = TestClient(create_app())
    r = client.get("/.well-known/agent-card.json")
    assert r.status_code == 200
    card = r.json()
    assert card["name"] == "Praveen Shahi Agent"
    assert card["represents"]["person"]["name"] == "Praveen Shahi"
    assert any(s["id"] == "fit_analysis" for s in card["skills"])
