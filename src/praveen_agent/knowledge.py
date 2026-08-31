"""Load YAML/Markdown knowledge into structured records and searchable chunks.

Each record has:
- kind:       identity | capability | experience | project | thinking | source
- id:         stable key
- title:      human label
- text:       flattened searchable text
- data:       original structured payload
- sources:    list of source ids (may be empty for derived records)
- confidence: VERIFIED | SOURCE_SUPPORTED | INFERENCE | UNKNOWN
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import yaml


@dataclass
class Record:
    kind: str
    id: str
    title: str
    text: str
    data: dict[str, Any] = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    confidence: str = "UNKNOWN"


@dataclass
class KnowledgeBase:
    records: list[Record]
    attested_entities: set[str]

    def by_kind(self, kind: str) -> list[Record]:
        return [r for r in self.records if r.kind == kind]

    def by_id(self, id_: str) -> Record | None:
        return next((r for r in self.records if r.id == id_), None)


def _flatten(value: Any) -> str:
    """Flatten a nested structure to a searchable text blob."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return " ".join(_flatten(v) for v in value)
    if isinstance(value, dict):
        return " ".join(f"{k} {_flatten(v)}" for k, v in value.items())
    return str(value)


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _record_from(kind: str, entry: dict[str, Any], id_key: str, title_keys: Iterable[str]) -> Record:
    id_ = entry.get(id_key) or entry.get("id") or entry.get("name") or entry.get("label", "")
    title = ""
    for k in title_keys:
        if v := entry.get(k):
            title = v if isinstance(v, str) else str(v)
            break
    text = _flatten(entry)
    return Record(
        kind=kind,
        id=str(id_),
        title=title or str(id_),
        text=text,
        data=entry,
        sources=list(entry.get("sources", []) or []),
        confidence=str(entry.get("confidence", "UNKNOWN")),
    )


def load_knowledge(knowledge_dir: Path) -> KnowledgeBase:
    records: list[Record] = []

    identity_path = knowledge_dir / "identity.yaml"
    if identity_path.exists():
        payload = _load_yaml(identity_path)
        records.append(Record(
            kind="identity",
            id="praveen",
            title="Praveen Shahi",
            text=_flatten(payload),
            data=payload,
            sources=list(payload.get("sources", []) or []),
            confidence=str(payload.get("confidence", "VERIFIED")),
        ))

    caps_path = knowledge_dir / "capabilities.yaml"
    if caps_path.exists():
        payload = _load_yaml(caps_path)
        for entry in payload.get("capabilities", []) or []:
            records.append(_record_from("capability", entry, "id", ("label", "id")))

    exp_path = knowledge_dir / "experience.yaml"
    if exp_path.exists():
        payload = _load_yaml(exp_path)
        for entry in payload.get("experience", []) or []:
            records.append(_record_from("experience", entry, "id", ("company", "id")))
        for entry in payload.get("education", []) or []:
            entry.setdefault("id", "edu_" + str(entry.get("institution", "")).lower().replace(" ", "_"))
            records.append(_record_from("education", entry, "id", ("degree", "institution")))

    amoris_path = knowledge_dir / "amoris.yaml"
    if amoris_path.exists():
        payload = _load_yaml(amoris_path)
        amoris = payload.get("amoris") or payload
        records.append(Record(
            kind="amoris",
            id="amoris_practice",
            title="Amoris — the practice",
            text=_flatten(amoris),
            data=amoris,
            sources=list(payload.get("sources", []) or []),
            confidence=str(payload.get("confidence", "VERIFIED")),
        ))
        for leak in amoris.get("four_leakages", []) or []:
            records.append(_record_from("sku", leak, "id", ("sku", "leak", "id")))

    proj_path = knowledge_dir / "projects.yaml"
    if proj_path.exists():
        payload = _load_yaml(proj_path)
        for entry in payload.get("projects", []) or []:
            records.append(_record_from("project", entry, "id", ("name", "id")))

    think_path = knowledge_dir / "thinking.md"
    if think_path.exists():
        text = think_path.read_text(encoding="utf-8")
        records.append(Record(
            kind="thinking",
            id="positioning_long_form",
            title="Praveen's positioning — long-form thinking",
            text=text,
            data={"markdown": text},
            sources=["master_profile"],
            confidence="VERIFIED",
        ))

    sources_path = knowledge_dir / "sources.yaml"
    if sources_path.exists():
        payload = _load_yaml(sources_path)
        for entry in payload.get("sources", []) or []:
            records.append(_record_from("source", entry, "id", ("label", "id")))

    evidence_path = knowledge_dir / "evidence.yaml"
    attested: set[str] = set()
    if evidence_path.exists():
        ev = _load_yaml(evidence_path)
        for bucket in (ev.get("attested_entities") or {}).values():
            if isinstance(bucket, list):
                for item in bucket:
                    if isinstance(item, str):
                        attested.add(item)

    return KnowledgeBase(records=records, attested_entities=attested)
