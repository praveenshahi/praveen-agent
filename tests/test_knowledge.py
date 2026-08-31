from praveen_agent.knowledge import load_knowledge


def test_loads_all_kinds(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    kinds = {r.kind for r in kb.records}
    for expected in {"identity", "capability", "experience", "project", "thinking", "source"}:
        assert expected in kinds, f"missing kind: {expected}"


def test_praveen_identity_present(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    identity = kb.by_id("praveen")
    assert identity is not None
    assert identity.confidence == "VERIFIED"
    assert "AI GTM Engineer" in identity.text


def test_shipped_projects_present(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    for pid in ("intel_echo", "clawbot", "rag_sales_kb", "amoris_diagnostic_app"):
        p = kb.by_id(pid)
        assert p is not None, f"expected project {pid} in knowledge base"
    # Clawbot must still carry the LangGraph attestation.
    assert "LangGraph" in kb.by_id("clawbot").text


def test_attested_entities_present(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    for e in (
        "LangGraph", "Clay", "Bland.ai", "Intel Echo", "Meta", "Amazon",
        "Dormant Lead Revenue Recovery", "Opportunity Scan",
        "Reactivation trigger", "Amoris",
    ):
        assert e in kb.attested_entities, f"missing attested entity: {e}"


def test_amoris_practice_loaded(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    amoris = kb.by_id("amoris_practice")
    assert amoris is not None
    assert amoris.kind == "amoris"
    assert "AI GTM agency" in amoris.text
    assert "Dormant Lead Revenue Recovery" in amoris.text


def test_amoris_skus_loaded(knowledge_dir):
    kb = load_knowledge(knowledge_dir)
    skus = kb.by_kind("sku")
    ids = {r.id for r in skus}
    assert {"forgotten_demand", "slow_response", "opportunity_friction", "decision_blindness"}.issubset(ids)
