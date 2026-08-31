# Praveen Agent — V1

A small, always-on public agent that represents **Praveen Shahi** (AI GTM
Engineer, Bengaluru) when he is offline. Answers questions about who he is,
what he has shipped, and whether his profile fits a given role or GTM problem.

Not a chatbot. Not an autonomous salesperson. Not a multi-agent swarm.
One agent, one small LangGraph, grounded in a hand-curated knowledge base.

## What it does

Four intents:

| Intent      | Example                                                     |
|-------------|-------------------------------------------------------------|
| `about`     | "Who is Praveen? What's his positioning?"                   |
| `amoris`    | "What is Amoris? Explain the Dormant Lead Revenue Recovery SKU." |
| `evidence`  | "What has he actually built with LangGraph?"                |
| `fit`       | "Would he be a good founding GTM hire for an AI SaaS?"      |

The `about` and `evidence` intents route to a cheap "simple" model; `fit`
routes to a stronger "strong" model. Router is trivially replaceable
(`src/praveen_agent/llm.py`).

Every response carries a `report` block naming which entities in the
answer are **attested** (found in `knowledge/evidence.yaml`) vs
**unverified**, and rolls those up into a single confidence label
(`VERIFIED`, `SOURCE_SUPPORTED`, `INFERENCE`, `UNKNOWN`). The agent never
turns an `UNKNOWN` claim into a `VERIFIED` one.

## Layout

```
praveen-agent/
├── knowledge/                 # canonical facts (YAML + one Markdown)
│   ├── identity.yaml
│   ├── capabilities.yaml
│   ├── experience.yaml
│   ├── projects.yaml
│   ├── evidence.yaml          # attested entities + provenance rules
│   ├── thinking.md
│   └── sources.yaml
├── src/praveen_agent/
│   ├── config.py              # env-driven settings
│   ├── knowledge.py           # YAML/Markdown loader → Record objects
│   ├── retrieval.py           # dependency-free TF-IDF index
│   ├── llm.py                 # provider adapters + router (mock/claude/openai/gemini/openrouter)
│   ├── verification.py        # attested vs unverified claim check
│   ├── graph.py               # LangGraph pipeline
│   ├── a2a.py                 # Agent Card + JSON-RPC dispatcher + task store
│   ├── seo.py                 # landing HTML, JSON-LD, robots, llms.txt, sitemap
│   └── server.py              # FastAPI wiring for every surface
├── tests/                     # pytest, no network
├── .well-known/agent-card.json
├── scripts/ask.py             # local CLI
├── Dockerfile
├── pyproject.toml
└── requirements.txt
```

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate   # or `.venv\Scripts\activate` on Windows
pip install -r requirements.txt
pip install -e .

# Ask via CLI (uses the mock provider — no API key needed)
python scripts/ask.py "Would Praveen be a good founding GTM hire for an AI SaaS company?"

# Serve HTTP
uvicorn praveen_agent.server:app --reload --port 8080
```

Then:

```bash
curl -s -X POST localhost:8080/agent \
  -H 'content-type: application/json' \
  -d '{"message": "What has Praveen actually built?"}' | jq
curl -s localhost:8080/health
curl -s localhost:8080/.well-known/agent-card.json
```

## Test

```bash
pytest -q
```

Tests never hit a network — `conftest.py` clears provider keys and pins
both routes to `mock`.

## Configure real models

Copy `.env.example` to `.env` and set:

```env
PRAVEEN_AGENT_SIMPLE_PROVIDER=claude
PRAVEEN_AGENT_STRONG_PROVIDER=claude
ANTHROPIC_API_KEY=sk-ant-...
# or use openai / gemini
```

Any provider whose key is missing silently falls back to `mock` — the
service stays up even with partial configuration.

## Docker

```bash
docker build -t praveen-agent .
docker run --rm -p 8080:8080 --env-file .env praveen-agent
```

## A2A protocol

Full A2A discovery + JSON-RPC 2.0 dispatch:

| Path | What |
|------|------|
| `GET /.well-known/agent-card.json` | Discovery document (spec v0.3.0). Advertises the JSON-RPC endpoint at `/a2a`. |
| `GET /.well-known/agent.json` | Legacy path some clients probe — same card. |
| `POST /a2a` | JSON-RPC 2.0 endpoint. Methods: `message/send`, `tasks/get`, `tasks/cancel`, `agent/authenticatedExtendedCard`. |

`message/send` creates a Task, runs the agent synchronously, and returns
the completed Task with the answer packaged as an artifact whose
`metadata` carries the intent, retrieval hits, and the verifier's
attested/unverified/confidence report.

Task state is in-memory. Fine for one uvicorn process behind nginx.
Multi-instance deploys should swap `InMemoryTaskStore` in
`src/praveen_agent/a2a.py` for a Redis-backed store — the `TaskStore`
protocol is the single seam.

Streaming (`message/stream`), push notifications, and multi-turn
input-required cycles are declared unsupported in the agent card and
respond with `-32601 Method not found`.

## SEO / AEO

Answer engines crawl three things; every one is served:

- `GET /` — human-crawlable HTML landing with JSON-LD (`Person`,
  `Organization`, `WebSite`, `SoftwareApplication`) cross-referenced by
  `@id` so amoris.in, Praveen, and the agent form one entity graph.
- `GET /llms.txt` — [llmstxt.org](https://llmstxt.org) directory.
- `GET /robots.txt` — explicit allow-list for GPTBot, ChatGPT-User,
  OAI-SearchBot, PerplexityBot, ClaudeBot, Google-Extended, CCBot,
  plus everyone. `Sitemap:` pointer.
- `GET /sitemap.xml`.

To close the loop with the marketing site, drop
[`deploy/amoris-site-embed.html`](deploy/amoris-site-embed.html) into
the site-wide `<head>` of amoris.in — it adds a `<link rel="alternate">`
pointing at the Agent Card and publishes the same JSON-LD graph on the
marketing side. The `@id` cross-references then merge into one entity
network in Google's Knowledge Graph.

## Deploy to `agent.amoris.in`

See [`deploy/README.md`](deploy/README.md). Ships a systemd unit,
nginx config, env-file template, and the amoris.in embed snippet.
Everything runs on the VPS; nothing runs on your laptop.

## Update the knowledge base

Edit YAML files under `knowledge/`. Confidence stays honest:

- `VERIFIED` — supported by the master profile or DOCX resume.
- `SOURCE_SUPPORTED` — in a source, source may be stale.
- `INFERENCE` — synthesis, must be qualified when surfaced.
- `UNKNOWN` — no coverage yet. Don't rewrite as `VERIFIED`.

New attested tool/company/product? Add it to
`knowledge/evidence.yaml → attested_entities` so the verifier stops
flagging it as unverified.

## What's deliberately out of scope for V1

- Vector DBs, embeddings, or graph databases.
- Multi-agent swarms.
- Autonomous outreach, job applications, or negotiations.
- Anything the agent could not answer honestly from `knowledge/`.
