"""Quick CLI to hit the agent locally without spinning up the server.

    python scripts/ask.py "Would Praveen be a good founding GTM hire?"
"""
from __future__ import annotations

import json
import sys

from praveen_agent.config import Settings
from praveen_agent.graph import Agent
from praveen_agent.knowledge import load_knowledge
from praveen_agent.llm import build_router_from_env
from praveen_agent.retrieval import Index


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python scripts/ask.py \"<question>\"", file=sys.stderr)
        return 2
    question = " ".join(sys.argv[1:])
    settings = Settings.from_env()
    kb = load_knowledge(settings.knowledge_dir)
    agent = Agent(kb=kb, index=Index.build(kb), router=build_router_from_env())
    result = agent.ask(question)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
