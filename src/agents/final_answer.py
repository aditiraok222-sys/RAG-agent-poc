# src/agents/final_answer.py

from typing import List, Dict


class FinalAnswerAgent:
    """
    Simple agent that takes the user query, retrieved chunks and tool outputs,
    and returns a final JSON response.

    This is deliberately simple for a tech evaluation: in a real system,
    an LLM would generate the answer text. Here we just stitch things together.
    """

    def build_answer(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        tools_used: List[Dict],
    ) -> Dict:
        # Build a simple text answer using whatever we have
        if retrieved_chunks:
            summary_lines = []
            for r in retrieved_chunks:
                summary_lines.append(
                    f"- From {r.get('doc_id', 'unknown')} "
                    f"(score={r.get('score', 0):.2f}): {r.get('text', '')[:200]}"
                )
            answer_text = (
                "Here is an answer based on the internal documents I found:\n\n"
                + "\n".join(summary_lines)
                + "\n\n(This is a simple prototype – a production system would use an LLM "
                  "to summarise these snippets more naturally.)"
            )
        else:
            answer_text = (
                "I did not find any strongly matching internal documents for this query. "
                "This prototype still returns a structured JSON response."
            )

        return {
            "answer": answer_text,
            "sources": [
                {
                    "doc_id": r.get("doc_id", "unknown"),
                    "score": float(r.get("score", 0)),
                    "excerpt": r.get("text", "")[:200],
                }
                for r in retrieved_chunks
            ],
            "tools_used": tools_used,
        }
