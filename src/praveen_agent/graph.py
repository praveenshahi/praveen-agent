"""LangGraph pipeline for the Praveen Agent.

Nodes:
  classify   →  detect intent (about | evidence | fit)
  retrieve   →  lexical retrieval over the knowledge base
  compose    →  assemble grounded prompt for the LLM
  generate   →  call the appropriate provider via the router
  verify     →  claim-level attestation check
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from .knowledge import KnowledgeBase, Record
from .llm import Message, Router
from .retrieval import Index
from .verification import ClaimReport, verify


Intent = str  # "about" | "evidence" | "fit"


class AgentState(TypedDict, total=False):
    question: str
    intent: Intent
    hits: list[dict[str, Any]]
    raw_hits: list[Any]  # list[tuple[Record, float]] — kept as Any so LangGraph passes it through untouched
    prompt: str
    answer: str
    report: dict[str, Any]


# --- classification -------------------------------------------------------

_AMORIS_TRIGGERS = ("amoris", "sku", "opportunity scan", "dormant lead", "revenue leak", "revenue recovery", "reactivation trigger", "loss ledger", "resolution ledger", "pilot", "managed system", "agency partnership")
_ABOUT_TRIGGERS = ("who is", "who's", "tell me about", "background", "positioning", "profile", "introduce")
_EVIDENCE_TRIGGERS = ("what has", "built", "shipped", "evidence", "proof", "portfolio", "projects", "worked on", "experience with", "tools used", "companies")
_FIT_TRIGGERS = ("good fit", "fit for", "right for", "would he", "match", "apply", "job description", "jd", "hire him", "founding gtm", "gtm hire", "founding sales", "startup", "role", "position")


def _classify(question: str) -> Intent:
    q = question.lower()
    # Fit is the most specific and wins if triggered.
    if any(t in q for t in _FIT_TRIGGERS):
        return "fit"
    if any(t in q for t in _AMORIS_TRIGGERS):
        return "amoris"
    if any(t in q for t in _EVIDENCE_TRIGGERS):
        return "evidence"
    if any(t in q for t in _ABOUT_TRIGGERS):
        return "about"
    return "about"


# --- prompt assembly ------------------------------------------------------

_SYSTEM = """You are the Praveen Agent — a public-facing AI that represents
Praveen Shahi and Amoris to other humans and AI agents.

Ground every claim in the CONTEXT block below. Do not invent tools, roles,
metrics, client names, or outcomes. If the context does not support a
claim, say so and offer to connect the visitor with Praveen at
praveenshahi13@gmail.com.

## About Amoris (canonical, per amorisdocs/AMORIS.md, 2026-08-27)
- Amoris is an **AI GTM agency**. Founder-led by Praveen Shahi, Bengaluru.
  Not an AI SaaS. Not a consulting firm. Not an audit shop.
- It builds **AI-powered revenue workflows inside the systems businesses
  already use**.
- Four leakages, one SKU each. Methodology: Find → Respond → Convert →
  Recover → Learn. Currently active: **SKU 01 — Dormant Lead Revenue
  Recovery** (01a B2C first, 01b B2B later).
- Architecture: n8n owns triggers/integrations; LangGraph owns reasoning.
- Amoris has **no client results yet**. Never claim any. Never invent
  client names, reply rates, revenue figures, or conversion rates.
- **A human approves every send.** Never call anything "autonomous",
  "fully automated", "hands-free", "AI agent that sells", or
  "replaces your SDR".

## About Praveen
- AI GTM Engineer, ex-Amazon, ex-Meta. 10+ years of revenue leadership,
  deliberate 2023 pivot into hands-on AI/agent building.
- Amazon = Fraud & Risk Analyst on the Risk Mining team.
- Meta = Payments & Risk Associate, contingent via Accenture. Never inflate.
- Never call him a "failed founder".

## Naming rules (glossary)
- Write **Amoris** — never "Amoris AI", "Amoris Labs", "AMORIS",
  "Amoris Inc", or "Amoris Pvt Ltd".
- Write **amoris.in** (lowercase, no www).
- Write **Praveen Shahi** on first use, then "Praveen".
- Retired offer names — never use: GTM Audit (paid), Done With You,
  Done For You, Tier 1 / Tier 2 Agency AI OS, Amoris AI SDR.

## Voice
- Open on the problem the reader already feels, before naming the solution.
- Numbers, not adjectives. Short sentences. Fragments when intentional.
- End with a specific ask — never a soft fade.
- Peer-to-peer. Founder-led ("I built", "I ran"). British English.
- Never use: leveraging · passionate about · thought leader · in today's
  rapidly evolving · game-changer · revolutionise · seamless · robust ·
  cutting-edge · unlock (as verb) · supercharge · 10x your pipeline.
"""

_INTENT_INSTRUCTIONS = {
    "about": "Answer the question about who Praveen is and how he positions himself. Two to four short paragraphs.",
    "amoris": ("Explain what Amoris is: AI GTM agency, four leakages, SKU model, method "
               "(Find → Respond → Convert → Recover → Learn), architecture (n8n + LangGraph), "
               "commercial funnel (Opportunity Scan → Pilot → Deployment → Managed system). "
               "Use canonical names verbatim; never call it a SaaS or consultancy."),
    "evidence": "Answer with concrete evidence — named projects, roles, metrics — pulled from the context.",
    "fit": ("Do a fit analysis: identify what the role/company/GTM problem needs, list which of "
            "Praveen's capabilities, shipped systems, and (if relevant) Amoris SKUs map to those "
            "needs, name genuine gaps honestly, and end with a one-line verdict."),
}


def _compose_prompt(question: str, intent: Intent, hits: list[tuple[Record, float]]) -> str:
    ctx_blocks: list[str] = []
    for record, score in hits:
        ctx_blocks.append(
            f"[{record.kind}:{record.id} | confidence={record.confidence} | score={score:.2f}]\n"
            f"{record.text.strip()[:1200]}"
        )
    ctx = "\n\n".join(ctx_blocks) if ctx_blocks else "(no matching context)"
    instr = _INTENT_INSTRUCTIONS[intent]
    return (
        f"QUESTION: {question}\n\n"
        f"INTENT: {intent}\n"
        f"TASK: {instr}\n\n"
        f"CONTEXT (retrieved knowledge, ranked):\n{ctx}"
    )


# --- graph ----------------------------------------------------------------

@dataclass
class Agent:
    kb: KnowledgeBase
    index: Index
    router: Router
    _graph: Any = field(init=False)

    def __post_init__(self) -> None:
        self._graph = self._build()

    def _build(self):
        g: StateGraph = StateGraph(AgentState)

        def classify(state: AgentState) -> AgentState:
            return {"intent": _classify(state["question"])}

        def retrieve(state: AgentState) -> AgentState:
            kinds = None
            if state["intent"] == "fit":
                kinds = ["capability", "experience", "project", "amoris", "sku", "identity"]
            elif state["intent"] == "evidence":
                kinds = ["project", "experience", "capability"]
            elif state["intent"] == "amoris":
                kinds = ["amoris", "sku", "capability", "project"]
            hits = self.index.search(state["question"], top_k=6, kinds=kinds)
            return {
                "hits": [{"id": r.id, "kind": r.kind, "score": s, "confidence": r.confidence} for r, s in hits],
                "raw_hits": hits,
            }

        def compose(state: AgentState) -> AgentState:
            raw = state.get("raw_hits", []) or []
            prompt = _compose_prompt(state["question"], state["intent"], raw)
            return {"prompt": prompt}

        def generate(state: AgentState) -> AgentState:
            provider = self.router.pick(state["intent"])
            answer = provider.generate([
                Message(role="system", content=_SYSTEM),
                Message(role="user", content=state["prompt"]),
            ])
            return {"answer": answer}

        def verify_node(state: AgentState) -> AgentState:
            report = verify(state["answer"], self.kb.attested_entities)
            raw = state.get("raw_hits", []) or []
            report.merge_confidence([r.confidence for r, _ in raw])
            return {"report": {
                "attested": report.attested,
                "unverified": report.unverified,
                "confidence": report.confidence,
            }}

        g.add_node("classify", classify)
        g.add_node("retrieve", retrieve)
        g.add_node("compose", compose)
        g.add_node("generate", generate)
        g.add_node("verify", verify_node)
        g.set_entry_point("classify")
        g.add_edge("classify", "retrieve")
        g.add_edge("retrieve", "compose")
        g.add_edge("compose", "generate")
        g.add_edge("generate", "verify")
        g.add_edge("verify", END)
        return g.compile()

    def ask(self, question: str) -> dict[str, Any]:
        result = self._graph.invoke({"question": question})
        # Strip the raw-hits internal payload from the outward-facing result.
        result.pop("raw_hits", None)
        return result
