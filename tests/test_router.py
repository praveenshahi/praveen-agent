from praveen_agent.llm import (
    Message,
    MockProvider,
    Router,
    build_provider,
    build_router_from_env,
)


def test_mock_provider_is_deterministic():
    p = MockProvider()
    out = p.generate([Message(role="user", content="Hello")])
    assert "mock-provider" in out
    assert "Hello" in out


def test_missing_key_falls_back_to_mock(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    p = build_provider("claude")
    assert p.name == "mock"


def test_router_picks_strong_for_fit():
    simple = MockProvider()
    strong = MockProvider()
    r = Router(simple=simple, strong=strong)
    assert r.pick("fit") is strong
    assert r.pick("about") is simple
    assert r.pick("evidence") is simple


def test_router_from_env_returns_mock_pair():
    r = build_router_from_env()
    assert r.simple.name == "mock"
    assert r.strong.name == "mock"
