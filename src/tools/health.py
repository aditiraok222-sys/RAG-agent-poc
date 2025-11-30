# src/tools/health.py

from typing import Dict


def health_check() -> Dict:
    """
    Simple mock 'system health' tool.
    In a real system this would check DB, cache, services, etc.
    """
    return {
        "status": "OK",
        "components": {
            "api": "OK",
            "vector_store": "OK",
            "llm": "mocked",
        },
    }
