"""A2A Agent Card.

Emits a JSON document conforming to the current A2A discovery convention
(https://<host>/.well-known/agent-card.json).
"""
from __future__ import annotations

from typing import Any

from .config import Settings


def build_agent_card(settings: Settings) -> dict[str, Any]:
    base = settings.public_url.rstrip("/")
    return {
        "name": "Praveen Shahi Agent",
        "description": (
            "Public-facing agent that represents Praveen Shahi and Amoris. "
            "Praveen is an AI GTM Engineer based in Bengaluru. Amoris is his "
            "AI GTM agency, building AI-powered revenue workflows inside the "
            "systems businesses already use."
        ),
        "url": f"{base}/agent",
        "provider": {
            "organization": "Amoris",
            "url": "https://amoris.in",
        },
        "represents": {
            "person": {
                "name": "Praveen Shahi",
                "email": "praveenshahi13@gmail.com",
                "location": "Bengaluru, India",
                "linkedin": "https://linkedin.com/in/praveenshahi",
                "github": "https://github.com/praveenshahi",
            },
            "organisation": {
                "name": "Amoris",
                "url": "https://amoris.in",
            },
        },
        "version": "0.1.0",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "authentication": {"schemes": ["public"]},
        "defaultInputModes": ["text"],
        "defaultOutputModes": ["text"],
        "skills": [
            {
                "id": "about_praveen",
                "name": "About Praveen",
                "description": "Who Praveen is, his positioning, his 2023 pivot into hands-on AI building.",
                "tags": ["identity", "positioning"],
            },
            {
                "id": "about_amoris",
                "name": "About Amoris",
                "description": "What Amoris is, the four revenue leakages, the SKU model, method (Find → Respond → Convert → Recover → Learn), architecture (n8n + LangGraph), and commercial funnel.",
                "tags": ["amoris", "agency", "gtm", "revenue-workflows"],
            },
            {
                "id": "evidence",
                "name": "Evidence of shipped work",
                "description": "Named projects and roles with metrics — Intel Echo (npm), Clawbot, RAG Sales KB, plus Great Learning / CrunchPrep / MsgKart operator record.",
                "tags": ["portfolio", "projects", "experience"],
            },
            {
                "id": "fit_analysis",
                "name": "Fit analysis for a role, company, or GTM problem",
                "description": "Given a role, company, or GTM problem, maps requirements to Praveen's evidence and to Amoris SKUs, and names honest gaps.",
                "tags": ["hiring", "fit", "role-match", "sku-fit"],
            },
        ],
    }
