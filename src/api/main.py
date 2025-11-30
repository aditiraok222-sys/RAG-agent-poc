# src/api/main.py

from fastapi import FastAPI, Depends, HTTPException, Header
from starlette import status
import logging
from pathlib import Path
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi import Request

from typing import Dict, Any

from fastapi import FastAPI
from pydantic import BaseModel

from src.agents.plan import PlanAgent
from src.agents.final_answer import FinalAnswerAgent
from src.tools.retrieve import retrieve_chunks
from src.tools.health import health_check


app = FastAPI(title="RAG Agent PoC")
# --- Security / Auth (mock) ---
API_KEY = "demo-secret-key"  # for real use this comes from env/Secrets Manager

def verify_api_key(x_api_key: str = Header(...)) -> str:
    """
    Simple API key check. In AWS this would be enforced via API Gateway
    or a Lambda authorizer. Here we just simulate it.
    """
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return x_api_key


# --- Templates for simple UI ---
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


planner = PlanAgent()
final_agent = FinalAnswerAgent()


class ChatRequest(BaseModel):
    query: str


@app.post("/chat")
def chat(
    body: ChatRequest,
    api_key: str = Depends(verify_api_key),
) -> Dict[str, Any]:

    """
    Main chat endpoint:
    1. Use PlanAgent to decide which tools to call.
    2. Call retrieval and/or health tools.
    3. Use FinalAnswerAgent to build the final JSON response.
    """
    query = body.query
    plan = planner.get_plan(query)

    action = plan.get("action")
    tools_used = []
    retrieved = []

    # Tool calling based on the plan
    if action == "CALL_RETRIEVE":
        retrieved = retrieve_chunks(query, top_k=3)
        tools_used.append(
            {
                "name": "RAG_RETRIEVE",
                "input": query,
                "output_summary": f"Retrieved {len(retrieved)} candidate documents",
            }
        )

    health_info = None
    if action == "CALL_HEALTH":
        health_info = health_check()
        tools_used.append(
            {
                "name": "HEALTH_CHECK",
                "input": "system status",
                "output_summary": f"Health status: {health_info.get('status')}",
            }
        )

    # Build final answer JSON
    response = final_agent.build_answer(query, retrieved, tools_used)

    # Optionally include health info explicitly
    if health_info is not None:
        response.setdefault("extra", {})
        response["extra"]["health"] = health_info

    return response


@app.get("/")
def root():
    return {"message": "RAG Agent PoC is running. Use POST /chat."}
