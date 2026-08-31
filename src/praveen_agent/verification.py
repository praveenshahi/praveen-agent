"""Claim verifier.

Scans a generated response for named entities. Every entity that matches
`attested_entities` (built from evidence.yaml) is marked ATTESTED; every
other capitalised token or known-tool-shaped token is UNVERIFIED.

The verifier is intentionally conservative: it produces a report, not a
rewrite. Callers decide what to do with UNVERIFIED entities — the FastAPI
server surfaces them in the response so a caller can see the confidence
picture at claim level.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable


# Words we never treat as claim-worthy entities even if capitalised.
_STOPWORDS = {
    "I", "He", "His", "The", "A", "An", "And", "Or", "But", "If", "In",
    "On", "For", "With", "As", "At", "By", "From", "To", "Of", "This",
    "That", "It", "Is", "Are", "Was", "Were", "Be", "Been", "Being",
    "Praveen", "Shahi", "Bengaluru", "India", "Amoris", "AI", "GTM",
    "Ex", "AIOS",
    "Engineer", "Manager", "Head", "Founder", "Analyst", "Associate",
    "Director", "Senior", "Lead", "Builder", "Consultant", "Project",
    "Product", "Sales", "Growth", "Marketing", "Strategy", "Enablement",
    "Voice", "Chat", "Knowledge", "Operations", "Payments", "Risk",
    "Fraud",
    "Would", "Could", "Should", "Does", "Do", "Did", "Has", "Have", "Had",
    "Yes", "No", "So", "Then", "Now", "Here", "There", "When", "Where",
    "Who", "Whom", "Whose", "Why", "How", "What", "Which",
    "QUESTION", "INTENT", "TASK", "CONTEXT", "ANSWER", "RULES", "NOTE",
    "SaaS", "PaaS", "IaaS", "SDR", "AE", "CSM", "PM", "CTO", "CEO", "COO",
    "CRM", "SEO", "SDK", "API", "APIs", "CLI", "UI", "UX", "REST", "HTTP",
    "PDF", "URL", "JSON", "YAML", "CSV",
    "MEDDIC", "SPIN", "OKR", "OKRs", "P&L", "ARR", "MRR", "OJT", "RPA",
    "LATAM", "US", "UK", "USA", "EU", "APAC",
    "VERIFIED", "SOURCE_SUPPORTED", "INFERENCE", "UNKNOWN",
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Sept",
    "Oct", "Nov", "Dec",
    "Joined", "Ran", "Authored", "Stood", "Exited", "Built", "Shipped",
    "Designed", "Deployed", "Grew", "Scaled", "Rebuilt", "Redesigned",
    "Partnered", "Advises", "Advised", "Delivered", "Led", "Trained",
    "GPT", "LLM", "LLMs", "SMB", "SMBs", "MVP", "POC", "IP",
    "Hyderabad", "Delhi", "Delhi-NCR", "Gurugram",
    "Kolkata", "Asia", "Africa",
    "Commercial", "Deliberate", "Ex-Amazon", "Ex-Meta",
    "AI-agent",
    "Also", "Additionally", "Meanwhile", "However", "Moreover",
    "Furthermore", "Nevertheless", "Otherwise", "Therefore", "Thus",
}

# Capital-start, word/hyphen body, plus optional inner dot-word groups
# (e.g. "Bland.ai"). Terminal punctuation (period, comma, semicolon) is
# never captured — trailing "." on "LangGraph." must not become part of
# the token.
_TOKEN_RE = re.compile(r"[A-Z][A-Za-z0-9\-]*(?:\.[A-Za-z0-9][A-Za-z0-9\-]*)*")
_MAX_PHRASE_WORDS = 4


@dataclass
class ClaimReport:
    attested: list[str] = field(default_factory=list)
    unverified: list[str] = field(default_factory=list)
    confidence: str = "VERIFIED"

    def merge_confidence(self, ctx_confidences: Iterable[str]) -> None:
        order = ["VERIFIED", "SOURCE_SUPPORTED", "INFERENCE", "UNKNOWN"]
        rank = {c: i for i, c in enumerate(order)}
        worst = 0
        for c in ctx_confidences:
            worst = max(worst, rank.get(c, len(order) - 1))
        if self.unverified:
            worst = max(worst, rank["INFERENCE"])
        self.confidence = order[worst]


def _add_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def verify(response_text: str, attested_entities: set[str]) -> ClaimReport:
    lower_attested = {e.lower(): e for e in attested_entities}
    attested: list[str] = []
    unverified: list[str] = []

    # Enumerate every capitalised token with its position.
    tokens = list(_TOKEN_RE.finditer(response_text))
    i = 0
    while i < len(tokens):
        # Try the longest attested phrase starting at token i (up to 4 words),
        # but only combine adjacent tokens separated by pure whitespace.
        matched_n = 0
        matched_canonical: str | None = None
        for n in range(min(_MAX_PHRASE_WORDS, len(tokens) - i), 0, -1):
            adjacent = True
            for j in range(1, n):
                between = response_text[tokens[i + j - 1].end():tokens[i + j].start()]
                if not between or not between.isspace():
                    adjacent = False
                    break
            if not adjacent:
                continue
            candidate = " ".join(tokens[i + k].group(0) for k in range(n))
            key = candidate.lower()
            if key in lower_attested:
                matched_n = n
                matched_canonical = lower_attested[key]
                break

        if matched_n and matched_canonical is not None:
            _add_unique(attested, matched_canonical)
            i += matched_n
            continue

        token = tokens[i].group(0)
        if token in _STOPWORDS:
            i += 1
            continue
        # Single-word attested match (case-insensitive fallback).
        if token.lower() in lower_attested:
            _add_unique(attested, lower_attested[token.lower()])
        else:
            _add_unique(unverified, token)
        i += 1

    return ClaimReport(attested=attested, unverified=unverified)
