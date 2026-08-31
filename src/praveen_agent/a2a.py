"""A2A (Agent-to-Agent) protocol.

Two surfaces:

1. **Agent Card** — the discovery document served at
   `/.well-known/agent-card.json`. Built by :func:`build_agent_card`.

2. **JSON-RPC 2.0 endpoint** — the protocol surface at `/a2a`. Speaks
   the current A2A spec's core methods:

   - ``message/send``          → run the agent synchronously; return a
                                 completed Task with the answer as an
                                 artifact.
   - ``tasks/get``             → fetch a Task by id.
   - ``tasks/cancel``          → mark a queued Task cancelled (best-effort
                                 in this single-instance V1).
   - ``agent/authenticatedExtendedCard`` → same as the public card here;
                                 present for spec compliance.

   Streaming (``message/stream``), push notifications, and multi-turn
   input-required cycles are declared unsupported in the agent card and
   respond with ``-32601 Method not found``.

Task storage is in-memory. That's fine for one process behind nginx on
one VPS. If you scale to more than one instance, swap
:class:`InMemoryTaskStore` for a Redis-backed store — the ``TaskStore``
protocol is what to satisfy.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

from .config import Settings


# ---------------------------------------------------------------------------
# Agent Card
# ---------------------------------------------------------------------------


def build_agent_card(settings: Settings) -> dict[str, Any]:
    base = settings.public_url.rstrip("/")
    return {
        # Spec-required top-level
        "protocolVersion": "0.3.0",
        "name": "Praveen Shahi Agent",
        "description": (
            "Public-facing agent that represents Praveen Shahi and Amoris. "
            "Praveen is an AI GTM Engineer based in Bengaluru. Amoris is his "
            "AI GTM agency, building AI-powered revenue workflows inside the "
            "systems businesses already use."
        ),
        "url": f"{base}/a2a",
        "preferredTransport": "JSONRPC",
        "provider": {
            "organization": "Amoris",
            "url": "https://amoris.in",
        },
        # Non-standard but harmless: who the agent represents.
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
        "documentationUrl": f"{base}/",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": True,
        },
        "securitySchemes": {},
        "security": [],
        "supportsAuthenticatedExtendedCard": False,
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [
            {
                "id": "about_praveen",
                "name": "About Praveen",
                "description": "Who Praveen is, his positioning, his 2023 pivot into hands-on AI building.",
                "tags": ["identity", "positioning", "praveen-shahi"],
                "examples": ["Who is Praveen Shahi?", "Tell me about Praveen's background."],
                "inputModes": ["text/plain"],
                "outputModes": ["text/plain"],
            },
            {
                "id": "about_amoris",
                "name": "About Amoris",
                "description": (
                    "What Amoris is — the four revenue leakages, the SKU model, method "
                    "(Find → Respond → Convert → Recover → Learn), architecture "
                    "(n8n + LangGraph), and commercial funnel."
                ),
                "tags": ["amoris", "ai-gtm-agency", "revenue-workflows", "sku"],
                "examples": [
                    "What is Amoris?",
                    "Explain the Dormant Lead Revenue Recovery SKU.",
                    "How does the Opportunity Scan work?",
                ],
                "inputModes": ["text/plain"],
                "outputModes": ["text/plain"],
            },
            {
                "id": "evidence",
                "name": "Evidence of shipped work",
                "description": (
                    "Named projects and roles with metrics — Intel Echo (npm), Clawbot, "
                    "RAG Sales KB, plus Great Learning / CrunchPrep / MsgKart operator record."
                ),
                "tags": ["portfolio", "projects", "experience"],
                "examples": [
                    "What has Praveen actually built?",
                    "Show his GTM leadership metrics.",
                ],
                "inputModes": ["text/plain"],
                "outputModes": ["text/plain"],
            },
            {
                "id": "fit_analysis",
                "name": "Fit analysis for a role, company, or GTM problem",
                "description": (
                    "Given a role, company, or GTM problem, maps requirements to Praveen's "
                    "evidence and to Amoris SKUs, and names honest gaps."
                ),
                "tags": ["hiring", "fit", "role-match", "sku-fit"],
                "examples": [
                    "Would Praveen be a good founding GTM hire for an AI SaaS?",
                    "Does Amoris fit an EdTech with 80K dormant leads?",
                ],
                "inputModes": ["text/plain"],
                "outputModes": ["text/plain"],
            },
        ],
    }


# ---------------------------------------------------------------------------
# Task store
# ---------------------------------------------------------------------------


@dataclass
class Task:
    id: str
    context_id: str
    state: str = "submitted"  # submitted | working | completed | failed | canceled
    history: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    status_message: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_a2a(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "contextId": self.context_id,
            "kind": "task",
            "status": {
                "state": self.state,
                "message": (
                    {
                        "role": "agent",
                        "parts": [{"kind": "text", "text": self.status_message}],
                    }
                    if self.status_message
                    else None
                ),
                "timestamp": _iso(self.updated_at),
            },
            "history": self.history,
            "artifacts": self.artifacts,
        }


class TaskStore(Protocol):
    def create(self, context_id: str | None = None) -> Task: ...
    def get(self, task_id: str) -> Task | None: ...
    def save(self, task: Task) -> None: ...


class InMemoryTaskStore:
    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def create(self, context_id: str | None = None) -> Task:
        task = Task(id=str(uuid.uuid4()), context_id=context_id or str(uuid.uuid4()))
        self._tasks[task.id] = task
        return task

    def get(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    def save(self, task: Task) -> None:
        task.updated_at = time.time()
        self._tasks[task.id] = task


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 dispatcher
# ---------------------------------------------------------------------------


def _iso(ts: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


def _rpc_error(rpc_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": rpc_id, "error": err}


def _rpc_result(rpc_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rpc_id, "result": result}


def _extract_text(message: dict[str, Any]) -> str:
    """A2A message.parts is a list; join every text part into one string."""
    parts = message.get("parts") or []
    chunks: list[str] = []
    for part in parts:
        if part.get("kind") == "text" or "text" in part:
            chunks.append(str(part.get("text", "")))
    return "\n".join(c for c in chunks if c).strip()


def dispatch(
    body: dict[str, Any],
    *,
    ask: callable,  # Agent.ask
    store: TaskStore,
    settings: Settings,
) -> dict[str, Any]:
    """Dispatch a single JSON-RPC 2.0 request. Batch requests are not
    supported (rare for A2A; can be added if needed)."""
    rpc_id = body.get("id")
    if body.get("jsonrpc") != "2.0" or "method" not in body:
        return _rpc_error(rpc_id, -32600, "Invalid Request")

    method = body["method"]
    params = body.get("params") or {}

    if method == "message/send":
        message = params.get("message") or {}
        text = _extract_text(message)
        if not text:
            return _rpc_error(rpc_id, -32602, "Invalid params: message text is empty")

        task = store.create(context_id=params.get("contextId"))
        task.state = "working"
        task.history.append({
            "role": "user",
            "parts": [{"kind": "text", "text": text}],
            "messageId": message.get("messageId") or str(uuid.uuid4()),
            "taskId": task.id,
            "contextId": task.context_id,
        })
        store.save(task)

        try:
            agent_result = ask(text)
        except Exception as exc:  # noqa: BLE001 — surface as JSON-RPC failure
            task.state = "failed"
            task.status_message = f"agent error: {exc}"
            store.save(task)
            return _rpc_result(rpc_id, task.to_a2a())

        answer = agent_result.get("answer", "")
        report = agent_result.get("report", {})
        task.artifacts.append({
            "artifactId": str(uuid.uuid4()),
            "name": "answer",
            "parts": [{"kind": "text", "text": answer}],
            "metadata": {
                "intent": agent_result.get("intent"),
                "hits": agent_result.get("hits", []),
                "confidence": report.get("confidence"),
                "attested": report.get("attested", []),
                "unverified": report.get("unverified", []),
            },
        })
        task.history.append({
            "role": "agent",
            "parts": [{"kind": "text", "text": answer}],
            "messageId": str(uuid.uuid4()),
            "taskId": task.id,
            "contextId": task.context_id,
        })
        task.state = "completed"
        store.save(task)
        return _rpc_result(rpc_id, task.to_a2a())

    if method == "tasks/get":
        task_id = params.get("id")
        if not task_id:
            return _rpc_error(rpc_id, -32602, "Invalid params: 'id' required")
        task = store.get(task_id)
        if not task:
            return _rpc_error(rpc_id, -32001, "Task not found", {"id": task_id})
        return _rpc_result(rpc_id, task.to_a2a())

    if method == "tasks/cancel":
        task_id = params.get("id")
        task = store.get(task_id) if task_id else None
        if not task:
            return _rpc_error(rpc_id, -32001, "Task not found", {"id": task_id})
        if task.state in {"completed", "failed", "canceled"}:
            return _rpc_error(rpc_id, -32002, "Task cannot be canceled",
                              {"id": task_id, "state": task.state})
        task.state = "canceled"
        store.save(task)
        return _rpc_result(rpc_id, task.to_a2a())

    if method == "agent/authenticatedExtendedCard":
        return _rpc_result(rpc_id, build_agent_card(settings))

    return _rpc_error(rpc_id, -32601, "Method not found", {"method": method})
