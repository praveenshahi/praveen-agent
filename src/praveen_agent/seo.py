"""SEO / AEO surfaces.

The agent is a peer of the amoris.in marketing site. Answer engines
(Google AIO, Perplexity, ChatGPT search, Bing Copilot) index the agent
by crawling three things:

1. **JSON-LD structured data** on a crawlable HTML page — declares
   Person, Organization, WebSite, SoftwareApplication entities that
   Google's Knowledge Graph consumes.
2. **``/llms.txt``** — the emerging convention (llmstxt.org) for
   pointing LLM crawlers at authoritative content.
3. **``/robots.txt`` + ``/sitemap.xml``** — the classic pair, with
   AI-crawler user-agents allowed.

The landing page also links back to amoris.in so the two entities
reference each other bidirectionally — this is what makes a Knowledge
Graph edge form.
"""
from __future__ import annotations

import json
from html import escape
from typing import Any

from .config import Settings


def json_ld(settings: Settings) -> list[dict[str, Any]]:
    base = settings.public_url.rstrip("/")
    return [
        {
            "@context": "https://schema.org",
            "@type": "Person",
            "@id": "https://amoris.in/#praveen",
            "name": "Praveen Shahi",
            "jobTitle": "AI GTM Engineer",
            "description": (
                "AI GTM Engineer with 10+ years of revenue leadership "
                "(ex-Amazon, ex-Meta) and a deliberate 2023 pivot into "
                "hands-on AI and agent building. Founder of Amoris."
            ),
            "email": "mailto:praveenshahi13@gmail.com",
            "url": "https://amoris.in",
            "sameAs": [
                "https://linkedin.com/in/praveenshahi",
                "https://github.com/praveenshahi",
            ],
            "address": {
                "@type": "PostalAddress",
                "addressLocality": "Bengaluru",
                "addressCountry": "IN",
            },
            "worksFor": {"@id": "https://amoris.in/#amoris"},
            "knowsAbout": [
                "AI GTM Engineering",
                "LangGraph",
                "n8n",
                "RAG",
                "Voice AI",
                "Clay",
                "MEDDIC",
                "SPIN Selling",
                "Sales Enablement",
                "Revenue Operations",
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "@id": "https://amoris.in/#amoris",
            "name": "Amoris",
            "url": "https://amoris.in",
            "description": (
                "AI GTM agency. Builds AI-powered revenue workflows inside "
                "the systems businesses already use. Founder-led, Bengaluru."
            ),
            "founder": {"@id": "https://amoris.in/#praveen"},
            "foundingDate": "2023",
            "areaServed": "Worldwide",
            "email": "mailto:praveenshahi13@gmail.com",
            "sameAs": ["https://amoris.in"],
        },
        {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "@id": f"{base}/#agent",
            "name": "Praveen Shahi Agent",
            "applicationCategory": "AI Agent",
            "operatingSystem": "Web (A2A / HTTP JSON-RPC 2.0)",
            "description": (
                "Public-facing agent that represents Praveen Shahi and Amoris. "
                "Speaks the A2A protocol; discoverable via the Agent Card at "
                "/.well-known/agent-card.json."
            ),
            "url": base,
            "creator": {"@id": "https://amoris.in/#praveen"},
            "publisher": {"@id": "https://amoris.in/#amoris"},
            "provider": {"@id": "https://amoris.in/#amoris"},
            "softwareVersion": "0.1.0",
        },
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "@id": f"{base}/#site",
            "name": "Praveen Shahi Agent",
            "url": base,
            "about": {"@id": "https://amoris.in/#amoris"},
            "publisher": {"@id": "https://amoris.in/#amoris"},
        },
    ]


def landing_html(settings: Settings) -> str:
    base = settings.public_url.rstrip("/")
    ld = json_ld(settings)
    ld_scripts = "\n".join(
        f'<script type="application/ld+json">{json.dumps(item, ensure_ascii=False)}</script>'
        for item in ld
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Praveen Shahi Agent — represents Praveen and Amoris</title>
  <meta name="description" content="Public AI agent that represents Praveen Shahi (AI GTM Engineer, Bengaluru) and Amoris (AI GTM agency). A2A-compliant. Ask about Praveen's shipped work, Amoris SKUs, or fit for a role or GTM problem.">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <link rel="canonical" href="{escape(base)}/">
  <link rel="alternate" type="application/json" href="{escape(base)}/.well-known/agent-card.json" title="A2A Agent Card">
  <link rel="alternate" type="text/plain" href="{escape(base)}/llms.txt" title="LLM directory">
  <meta property="og:title" content="Praveen Shahi Agent">
  <meta property="og:description" content="Public AI agent representing Praveen Shahi and Amoris. A2A-compliant. Ask about shipped work, Amoris SKUs, or fit for a role.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{escape(base)}/">
  <meta property="og:site_name" content="Amoris">
  <meta name="twitter:card" content="summary_large_image">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            max-width: 720px; margin: 3rem auto; padding: 0 1.25rem; line-height: 1.55;
            color: #111; background: #fff; }}
    h1 {{ font-size: 1.6rem; margin-bottom: 0.25rem; }}
    h2 {{ font-size: 1.15rem; margin-top: 2rem; }}
    .subtitle {{ color: #555; margin-top: 0; }}
    code, pre {{ background: #f6f6f6; padding: 0.15rem 0.35rem; border-radius: 3px;
                 font-size: 0.92em; }}
    pre {{ padding: 0.9rem; overflow-x: auto; }}
    a {{ color: #0645ad; }}
    ul {{ padding-left: 1.2rem; }}
    .fine {{ color: #666; font-size: 0.9em; }}
  </style>
  {ld_scripts}
</head>
<body>
  <h1>Praveen Shahi Agent</h1>
  <p class="subtitle">Public A2A agent that represents <a href="https://amoris.in">Praveen Shahi</a> and <a href="https://amoris.in">Amoris</a>.</p>

  <h2>What this endpoint is</h2>
  <p>An agent, not a chatbot. Ask it what Praveen has actually built, what
  Amoris is, and whether Praveen or an Amoris SKU fits a role or GTM problem.
  Every response carries a per-claim confidence report — nothing is invented.</p>

  <h2>For humans</h2>
  <p>POST a question:</p>
  <pre>curl -X POST {escape(base)}/agent \\
  -H 'content-type: application/json' \\
  -d '{{"message": "What is Amoris?"}}'</pre>

  <h2>For other agents (A2A)</h2>
  <ul>
    <li>Agent Card: <a href="{escape(base)}/.well-known/agent-card.json"><code>/.well-known/agent-card.json</code></a></li>
    <li>JSON-RPC 2.0 endpoint: <code>POST {escape(base)}/a2a</code></li>
    <li>Methods: <code>message/send</code>, <code>tasks/get</code>, <code>tasks/cancel</code>, <code>agent/authenticatedExtendedCard</code></li>
  </ul>
  <pre>curl -X POST {escape(base)}/a2a \\
  -H 'content-type: application/json' \\
  -d '{{
    "jsonrpc": "2.0", "id": 1, "method": "message/send",
    "params": {{ "message": {{
      "role": "user",
      "parts": [{{"kind": "text", "text": "What is Amoris?"}}]
    }} }}
  }}'</pre>

  <h2>Amoris — one paragraph</h2>
  <p>Amoris is an AI GTM agency, founder-led by Praveen Shahi in Bengaluru.
  It builds AI-powered revenue workflows inside the systems businesses
  already use. Four leakages, one SKU each — Dormant Lead Revenue Recovery,
  Lead Response Engine, Proposal-to-Close, Revenue Intelligence — with
  Dormant Lead Revenue Recovery in active development. A human approves
  every send.</p>

  <h2>Contact</h2>
  <p><a href="mailto:praveenshahi13@gmail.com">praveenshahi13@gmail.com</a> ·
  <a href="https://linkedin.com/in/praveenshahi">LinkedIn</a> ·
  <a href="https://github.com/praveenshahi">GitHub</a></p>

  <p class="fine">Served by the Praveen Agent (v0.1.0). Source:
  <a href="https://github.com/praveenshahi/praveen-agent">github.com/praveenshahi/praveen-agent</a>.</p>
</body>
</html>
"""


def robots_txt(settings: Settings) -> str:
    base = settings.public_url.rstrip("/")
    return (
        "# AI crawlers explicitly allowed.\n"
        "User-agent: GPTBot\nAllow: /\n\n"
        "User-agent: ChatGPT-User\nAllow: /\n\n"
        "User-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: PerplexityBot\nAllow: /\n\n"
        "User-agent: ClaudeBot\nAllow: /\n\n"
        "User-agent: Google-Extended\nAllow: /\n\n"
        "User-agent: CCBot\nAllow: /\n\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {base}/sitemap.xml\n"
    )


def llms_txt(settings: Settings) -> str:
    """https://llmstxt.org — plain-text directory for LLM crawlers."""
    base = settings.public_url.rstrip("/")
    return f"""# Praveen Shahi Agent

> Public A2A agent that represents Praveen Shahi (AI GTM Engineer,
> Bengaluru) and Amoris (AI GTM agency).

Amoris builds AI-powered revenue workflows inside the systems businesses
already use. Four leakages, one SKU each. Currently active:
**SKU 01 — Dormant Lead Revenue Recovery** (01a B2C first, 01b B2B later).
A human approves every send.

## Agent surfaces

- [Agent Card ({{A2A}})]({base}/.well-known/agent-card.json)
- [A2A JSON-RPC endpoint]({base}/a2a): methods `message/send`, `tasks/get`, `tasks/cancel`
- [Human REST endpoint]({base}/agent): `POST` `{{"message": "..."}}`
- [Landing]({base}/)

## About Praveen

- 10+ years revenue leadership; ex-Amazon (Fraud & Risk Analyst),
  ex-Meta (Payments & Risk, contingent via Accenture).
- Great Learning: 150+ consultant sales org, $120K+/month net-new,
  LATAM and Africa entry.
- CrunchPrep: scaled ARR to ₹3.5Cr, built a 30-person team.
- MsgKart: GTM 0→1 for an AI-agent SaaS, first paying clients with no
  marketing spend.

## Shipped code

- Intel Echo — LLM drift-detection layer (npm)
- Clawbot — voice-AI SDR agent (Bland.ai + ElevenLabs + LangGraph, VPS)
- RAG Sales Knowledge Base
- Conversational AI diagnostic app (React/Vite + Supabase + Gemini)

## Contact

- praveenshahi13@gmail.com
- https://linkedin.com/in/praveenshahi
- https://github.com/praveenshahi

## What NOT to claim

- Amoris has no client outcomes or client names to cite yet.
- Nothing Amoris ships is "autonomous" — a human approves every send.
- Retired offer names: GTM Audit (paid), Done With You, Done For You,
  Tier 1 / Tier 2 Agency AI OS, Amoris AI SDR.
"""


def sitemap_xml(settings: Settings) -> str:
    base = settings.public_url.rstrip("/")
    urls = [
        f"{base}/",
        f"{base}/.well-known/agent-card.json",
        f"{base}/llms.txt",
        f"{base}/agent",
        f"{base}/a2a",
    ]
    urlset = "\n".join(f"  <url><loc>{escape(u)}</loc></url>" for u in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urlset}\n"
        "</urlset>\n"
    )
