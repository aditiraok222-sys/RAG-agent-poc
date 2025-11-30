"""
Mock planning agent that decides whether to call retrieval, health, or answer directly.

Rules:
- CALL_HEALTH if query contains 'status', 'health', or 'system'
- CALL_RETRIEVE if query looks knowledge-based (contains question words or technical terms)
- ANSWER otherwise
"""

from typing import Dict


def plan(query: str) -> Dict:
    q = query.lower()
    if any(tok in q for tok in ["status", "health", "system"]):
        return {"action": "CALL_HEALTH", "reason": "query mentions status/health/system"}

    # naive knowledge-based detection
    knowledge_tokens = ["how", "what", "when", "where", "why", "explain", "error", "install", "setup", "docs", "documentation", "guide", "describe"]
    if any(tok in q for tok in knowledge_tokens) or q.strip().endswith("?"):
        return {"action": "CALL_RETRIEVE", "reason": "query appears knowledge-based"}

    return {"action": "ANSWER", "reason": "no tool call required"}

class PlanAgent:
    """
    Simple wrapper around the plan() function so other modules
    can use PlanAgent() and call .get_plan() or just call the
    instance directly.
    """
    def get_plan(self, query: str) -> Dict:
        return plan(query)

    def __call__(self, query: str) -> Dict:
        return plan(query)

