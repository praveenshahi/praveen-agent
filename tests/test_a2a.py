from fastapi.testclient import TestClient

from praveen_agent.server import create_app


def _rpc(client, method, params=None, rpc_id=1):
    payload = {"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params or {}}
    return client.post("/a2a", json=payload).json()


def test_message_send_returns_completed_task():
    c = TestClient(create_app())
    body = _rpc(c, "message/send", {
        "message": {
            "role": "user",
            "parts": [{"kind": "text", "text": "What is Amoris?"}],
        }
    })
    assert "result" in body, body
    task = body["result"]
    assert task["kind"] == "task"
    assert task["status"]["state"] == "completed"
    assert task["id"]
    assert task["contextId"]
    # Answer arrives as an artifact.
    assert task["artifacts"], task
    answer_parts = task["artifacts"][0]["parts"]
    assert any(p.get("kind") == "text" and p.get("text") for p in answer_parts)
    # Metadata carries the verifier's report.
    meta = task["artifacts"][0]["metadata"]
    assert meta["intent"] in {"about", "amoris", "evidence", "fit"}
    assert "confidence" in meta


def test_tasks_get_roundtrip():
    c = TestClient(create_app())
    sent = _rpc(c, "message/send", {
        "message": {"role": "user", "parts": [{"kind": "text", "text": "Who is Praveen?"}]},
    })
    task_id = sent["result"]["id"]
    got = _rpc(c, "tasks/get", {"id": task_id}, rpc_id=2)
    assert got["result"]["id"] == task_id
    assert got["result"]["status"]["state"] == "completed"


def test_tasks_get_missing_returns_error():
    c = TestClient(create_app())
    body = _rpc(c, "tasks/get", {"id": "no-such-task"}, rpc_id=42)
    assert "error" in body
    assert body["error"]["code"] == -32001


def test_unknown_method_returns_method_not_found():
    c = TestClient(create_app())
    body = _rpc(c, "message/stream", {"message": {"parts": []}}, rpc_id=7)
    assert body["error"]["code"] == -32601


def test_invalid_jsonrpc_shape():
    c = TestClient(create_app())
    # Missing 'method'
    body = c.post("/a2a", json={"jsonrpc": "2.0", "id": 1}).json()
    assert body["error"]["code"] == -32600


def test_agent_card_v03_shape():
    c = TestClient(create_app())
    card = c.get("/.well-known/agent-card.json").json()
    assert card["protocolVersion"] == "0.3.0"
    assert card["preferredTransport"] == "JSONRPC"
    assert card["url"].endswith("/a2a")
    assert any(s["id"] == "about_amoris" for s in card["skills"])
    # Legacy fallback path should also serve the same card.
    legacy = c.get("/.well-known/agent.json").json()
    assert legacy["name"] == card["name"]


def test_seo_surfaces():
    c = TestClient(create_app())
    landing = c.get("/")
    assert landing.status_code == 200
    body = landing.text
    assert "application/ld+json" in body
    assert "agent-card.json" in body
    assert "Amoris" in body

    robots = c.get("/robots.txt").text
    assert "GPTBot" in robots
    assert "PerplexityBot" in robots
    assert "Sitemap:" in robots

    llms = c.get("/llms.txt").text
    assert "Praveen Shahi Agent" in llms
    assert "Amoris" in llms

    sitemap = c.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert "<urlset" in sitemap.text
    assert "agent-card.json" in sitemap.text
