from praveen_agent.knowledge import load_knowledge
from praveen_agent.retrieval import Index


def test_retrieves_amoris_practice_for_agency_query(knowledge_dir):
    idx = Index.build(load_knowledge(knowledge_dir))
    hits = idx.search("What is Amoris? AI GTM agency revenue leakage SKU")
    assert hits, "expected at least one hit"
    top_ids = [r.id for r, _ in hits[:3]]
    assert "amoris_practice" in top_ids


def test_retrieves_sku_for_dormant_lead_query(knowledge_dir):
    idx = Index.build(load_knowledge(knowledge_dir))
    hits = idx.search("dormant leads reactivation trigger loss ledger resolution")
    top_ids = [r.id for r, _ in hits[:5]]
    # Amoris practice OR the specific SKU should surface first.
    assert "amoris_practice" in top_ids or "forgotten_demand" in top_ids


def test_retrieves_msgkart_for_gtm_zero_pipeline(knowledge_dir):
    idx = Index.build(load_knowledge(knowledge_dir))
    hits = idx.search("closed first paying clients zero marketing spend")
    top_ids = [r.id for r, _ in hits[:5]]
    assert "msgkart" in top_ids


def test_retrieves_clay_evidence(knowledge_dir):
    idx = Index.build(load_knowledge(knowledge_dir))
    hits = idx.search("Clay waterfall enrichment outbound")
    top_ids = [r.id for r, _ in hits[:5]]
    # Either the capability or the shipped product should surface.
    assert "ai_gtm_engineering" in top_ids or "intel_echo_gtm" in top_ids


def test_kind_filter_narrows_results(knowledge_dir):
    idx = Index.build(load_knowledge(knowledge_dir))
    hits = idx.search("built shipped LangGraph", kinds=["project"])
    kinds = {r.kind for r, _ in hits}
    assert kinds.issubset({"project"})
