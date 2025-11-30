# RAG Agent PoC – Agentic Retrieval-Augmented Generation

This project is a **Proof of Concept for an Agentic RAG (Retrieval-Augmented Generation) assistant** that answers questions based on a private internal document set (HR, IT, policies, etc.).

The system:

- Decides **when to call tools** (health checks, retrieval) vs when to answer directly  
- Retrieves relevant internal documents  
- Returns a **structured JSON response** with:
  - `answer`
  - `sources` (documents used)
  - `tools_used`
  - `plan` (what the planner decided)
  - optional `extra.health` block

It is implemented locally using Python & FastAPI, but the **architecture and code structure are designed so the same flow can be deployed on AWS using GenAI services (Amazon Bedrock, S3, OpenSearch, Lambda, API Gateway, CloudWatch)**.

---

## 1. Project Structure

```text
rag-agent-ai/
├── sample_docs/              # Private document dataset (HR, IT, policies, etc.)
├── src/
│   ├── api/
│   │   └── main.py           # FastAPI app, /chat endpoint, security, simple UI
│   ├── agents/
│   │   ├── plan.py           # PlanAgent - decides which tools to call
│   │   └── final_answer.py   # FinalAnswerAgent - builds final JSON answer
│   ├── embeddings/
│   │   ├── __init__.py
│   │   └── embedder.py       # Embedding client (local model; maps to Bedrock)
│   ├── ingest/
│   │   └── ingest_docs.py    # Ingestion pipeline (builds simple vector store)
│   ├── tools/
│   │   ├── health.py         # Health tool - returns system health info
│   │   └── retrieve.py       # Retrieval tool - searches document set
│   └── vectorstore/
│       └── embeddings.json   # Stored embeddings + metadata (local "vector store")
├── venv/                     # Python virtual environment
├── requirements.txt          # Python dependencies
└── README.md                 # This file

## 2. High-Level Flow

User sends query to /chat with an API key header.

PlanAgent analyses the query and decides:

CALL_HEALTH → call health tool

CALL_RETRIEVE → call retrieval tool (RAG)

ANSWER → answer directly without tools (for simple chit-chat).

Tools run:

Retrieval tool searches the embedded document store and returns top matches.

Health tool returns a structured health status.

FinalAnswerAgent combines:

query

retrieved docs (if any)

tool outputs
into a single JSON response.

Response is returned to client.

3. 3. Local Implementation Details
3.1 Ingestion Pipeline

Command:

python -m src.ingest.ingest_docs

What it does:
Reads all .txt files from sample_docs/

Uses a SentenceTransformers model (all-MiniLM-L6-v2) to create embeddings

Stores them as a list of JSON objects in src/vectorstore/embeddings.json, each with:

doc_id

text

embedding (vector)

AWS Mapping:
In AWS, this step would run as a Lambda or container job that:

Reads documents from Amazon S3

Calls an Amazon Bedrock embedding model

Stores vectors in Amazon OpenSearch Service (or a pgvector-enabled Aurora/DynamoDB).

3.2 Embeddings Layer

File: src/embeddings/embedder.py

Wraps a local SentenceTransformer model in an Embedder class.

Provides a method embed(text: str) -> List[float].

AWS Mapping:
Replace the local model with a BedrockEmbeddingClient that calls Amazon Bedrock via boto3:

Send text to a Bedrock embedding model

Store the returned vector in OpenSearch.

3.3 Tools
a) Retrieval Tool (src/tools/retrieve.py)

Loads vectors from embeddings.json

Encodes the query

Returns top-k documents with cosine similarity scores and excerpts

AWS Mapping:

Query OpenSearch vector index using the query embedding from Bedrock.

b) Health Tool (src/tools/health.py)

Returns a mock status structure, e.g.:

{
  "status": "OK",
  "components": {
    "api": "OK",
    "vector_store": "OK",
    "llm": "mocked"
  }
}


AWS Mapping:

Implement as a Lambda function querying CloudWatch metrics and returning real system health.

3.4 Agents
PlanAgent (src/agents/plan.py)

Input: user query (string)

Output: {"action": "...", "reason": "..."} where action is one of:

CALL_HEALTH

CALL_RETRIEVE

ANSWER

Implements simple rules:

Health-related keywords → CALL_HEALTH

Question-like / technical keywords → CALL_RETRIEVE

Else → ANSWER

AWS Mapping:

In production, this would be an LLM prompt to Bedrock:
“Given this user query, decide which tools to call and return a JSON plan.”

FinalAnswerAgent (src/agents/final_answer.py)

Input:

query

retrieved documents (if any)

tools_used

health info (optional)

Output: structured JSON:

{
  "answer": "...",
  "sources": [
    {
      "doc_id": "security_guidelines.txt",
      "score": 0.50,
      "excerpt": "Title: IT Security Guidelines..."
    }
  ],
  "tools_used": [
    {
      "name": "RAG_RETRIEVE",
      "input": "...",
      "output_summary": "..."
    }
  ],
  "plan": {
    "action": "CALL_RETRIEVE",
    "reason": "query appears knowledge-based"
  },
  "extra": {
    "health": { ... }
  }
}


AWS Mapping:

In AWS, this would be a final Bedrock chat completion that:

Takes the retrieved documents + tool outputs

Returns a user-friendly answer while also preserving structured metadata.

3.5 API Layer (FastAPI)

File: src/api/main.py

POST /chat

Body: {"query": "string"}

Header: x-api-key: demo-secret-key (mock security)

Flow:

verify_api_key checks the header

PlanAgent decides which tools to call

retrieve and/or health tools are executed

FinalAnswerAgent builds the final JSON

Response returned to client

Also available:

GET / – simple health/info

GET /docs – Swagger UI

AWS Mapping:

Expose /chat via API Gateway.

Backend could be:

A Lambda function running the FastAPI app with Mangum, or

A containerized FastAPI app on ECS Fargate behind an ALB.

x-api-key maps to API Gateway API Keys / IAM / Cognito.

4. AWS-Native Architecture (Intended Design)
Although this repo runs locally, it is structured to map cleanly onto AWS.

4.1 Component Mapping
| Functionality        | Local Implementation           | AWS Service (Intended)                   |
| -------------------- | ------------------------------ | ---------------------------------------- |
| Document storage     | `sample_docs/`                 | S3 bucket (`company-knowledge-bucket`)   |
| Embeddings           | `SentenceTransformers` (local) | Amazon Bedrock embedding model           |
| Vector index         | JSON `embeddings.json`         | Amazon OpenSearch Service vector index   |
| Planner & Answer LLM | Rule-based / Python agents     | Amazon Bedrock text model (Claude/Titan) |
| Health tool          | Mock Python function           | Lambda + CloudWatch metrics              |
| API / Orchestration  | FastAPI + Uvicorn              | API Gateway + Lambda / ECS Fargate       |
| Auth                 | `x-api-key` header check       | API Gateway API Keys / IAM / Cognito     |
| Logging & Monitoring | Python `logging` stdout        | CloudWatch Logs + Metrics + Alarms       |

4.2 Architecture Diagram (Conceptual)
flowchart TD
    User["Client (Web / Postman / App)"] -->|HTTPS /chat| APIGW["Amazon API Gateway"]

    APIGW --> LambdaAPI["Chat Lambda / FastAPI on ECS"]

    LambdaAPI -->|Plan & Answer| Bedrock["Amazon Bedrock\n(LLM for planning & answers)"]
    LambdaAPI -->|Embed Query & Docs| BedrockEmb["Amazon Bedrock\n(Embedding model)"]

    LambdaAPI -->|Vector Search| OpenSearch["Amazon OpenSearch Service\n(Vector Index)"]
    LambdaAPI -->|Read Docs| S3["Amazon S3\n(Policy & IT Docs)"]

    LambdaAPI -->|Health Check Tool| HealthLambda["Health Lambda"]
    HealthLambda --> CloudWatch["Amazon CloudWatch\n(Metrics & Logs)"]

5. Running the Project Locally
5.1 Prerequisites

Python 3.10+

Git

(Optional) virtual environment

5.2 Setup
git clone <your-repo-url>
cd rag-agent-ai

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
5.3 Ingest Documents
5.4 Run the API

6. Example Queries
Health
{
  "query": "What is the system health status?"
}

Policy / RAG
{
  "query": "What are the key IT security guidelines for employees?"
}

7. Future Extensions

Replace rule-based planner with Bedrock LLM agent.

Store vectors in OpenSearch instead of local JSON.

Deploy API behind API Gateway + Lambda/ECS.

Add more tools: ticket creation, HR system lookup, incident logging.

8. Summary

This PoC implements an Agentic RAG flow locally and is structured so each component maps directly to an AWS service. It demonstrates:

Planning agent

Tool calling (retrieval + health)

Retrieval-augmented answers over private documents

Basic API key security

Clear AWS-native architecture for future deployment.
