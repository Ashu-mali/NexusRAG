# NexusRAG

**Evidence-first document intelligence with local AI.**

NexusRAG is a hybrid retrieval-augmented generation (RAG) application that answers questions about uploaded documents with exact source quotes, independent grounding checks, explicit uncertainty and authenticated workspaces. Built as an AI/ML engineering portfolio project through AI-assisted development, local deployment and iterative debugging.

[Case study](docs/portfolio-case-study.md) · [Validation report](docs/repair-report.md) · [Demo steps](docs/demo-script.md)

## Key features

- **Hybrid search:** BM25 keyword retrieval + Nomic embeddings in Qdrant, reciprocal rank fusion and MiniLM neural reranking.
- **Evidence-grounded answers:** Pydantic output validation, exact source ID/quote checks, NLI entailment and relevance.
- **Conservative coverage:** direct extractive route for narrow quantity and advance-notice questions; general Qwen generation and model-based review for other queries.
- **Private workspaces:** JWT authentication, SQL owner filters, vector candidate ID isolation and SQL-persisted conversation history.
- **Local deployment:** FastAPI, PostgreSQL, Qdrant, React, TypeScript, Tailwind, Docker Compose and Ollama. No paid model API needed.
- **User workflow:** upload PDF, DOCX or TXT, ask a question, inspect citations and review workspace activity.

## Demo

The repository includes a fictional policy, `sample_policy.txt`.

**Q:** How many days of remote work per month may employees request?

> Employees may request up to five days of remote work per month.
>
> Source: sample_policy.txt · Text

An approval-authority question correctly abstains in the live evaluation because submission to a manager does not establish who approves the request.

## Architecture

```mermaid
flowchart TD
    U["React / TypeScript workspace"] --> A["FastAPI + JWT"]
    A --> P["Prepare question and resolve context"]
    A --> DB[("PostgreSQL: scoped chunks, metadata, history")]
    P --> S["Search tenant-owned chunks"]
    DB --> S
    S --> BM["BM25 lexical search"]
    S --> V["Nomic embeddings / Qdrant"]
    BM --> F["Reciprocal rank fusion"]
    V --> F
    F --> R["MiniLM reranking"]
    R --> D{"Narrow extractive match?"}
    D -->|Yes| X["Exact source span"]
    D -->|No| L["Qwen structured claims"]
    X --> G["Exact quotes + NLI + relevance"]
    L --> G
    G --> C["Coverage check / abstain"]
    C --> U
```

LangGraph orchestrates prepare, search, generate and check. Direct extraction is intentionally limited to unambiguous single-chunk question grammars; general queries remain model-based. Streaming emits verified claim events via NDJSON, not raw token streaming.

## Measured results

Verified in the local Windows Docker deployment on 19 December 2026.

| Check | Result |
| --- | --- |
| Backend automated suite | **64/64 passed** |
| Live smoke suite | **9/9 passed** (synthetic policy, including repeated questions) |
| Compose services | **4/4 healthy** |
| Initial scoped quantity question | 19.490 s |
| Warm repeat, quantity | 0.893 s |
| Warm repeat, deadline | 0.890 s |
| Unsupported approval-authority question | Correct abstention, 34.256 s |

The initial and warm timings reflect different model/cache states. These results are not a general accuracy benchmark or a latency guarantee. The frontend had three authentication tests and a successful TypeScript/Vite build in the earlier integrated verification; frontend source remains unchanged.

See [validation report](docs/repair-report.md) for the full live results and known limits.

## Run locally (Windows)

**Prerequisites:** Docker Desktop (Linux engine running), Ollama, adequate RAM and disk space. Reserve localhost ports 8000 and 5173. Stop other services using those ports first.

```cmd
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
powershell -ExecutionPolicy Bypass -File .\setup.ps1
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Open **http://localhost:5173**. Register, upload `sample_policy.txt` and ask a question. Swagger: http://127.0.0.1:8000/docs.

The setup script creates a local `.env` with random database and signing secrets. Never commit it. The Compose API container contacts Ollama at `host.docker.internal:11434`; configure access only on trusted interfaces if required. First inference may download open neural model weights. Use `docker compose down` to stop services without deleting persistent data.

## Test

```cmd
docker compose run --rm --no-deps api python -m pytest -q
docker compose exec -T api python acceptance.py
```

Live acceptance uses a uniquely named temporary PostgreSQL schema and Qdrant collection with synthetic documents. The test checks tenant isolation, supported and unsupported questions, repeated extractive cases, injection screening and streaming/conversation access. Unit tests isolate storage and use deterministic model doubles where appropriate.

## Repository structure

```text
backend/
  main.py          FastAPI, ingestion, retrieval orchestration
  retrieval.py     BM25, RRF, Ollama, structured claim validation
  advanced.py      MiniLM reranking, NLI and relevance
  answerability.py Coverage and narrow exact extraction
  workflow.py      LangGraph workflow
  vector_index.py  Scoped Qdrant indexing/search
  storage.py       SQLAlchemy and metadata
  auth.py          Scrypt and JWT authentication
  acceptance.py    Live smoke suite
frontend/         React + TypeScript + Tailwind
docs/             Case study, demo and validation evidence
compose.yaml      Local services and volumes
sample_policy.txt Fictional policy for testing
```

## Limitations and next steps

This is a local portfolio application, not a security-audited or production-hardened service. It has no OCR, TLS, rate limiting, account recovery, native graph checkpoints or complete concurrent conversation protection. Qdrant stale points are excluded by authorization filters rather than physically purged. Corpus size is bounded. The extractive grammar is narrow and model grounding/review is imperfect; wider labeled quality and load evaluation is future work. The models have independent terms/licenses. No private data or deployment credentials are included.

## Author

Ashvini Sanjaykumar Mali — B.Tech Artificial Intelligence & Machine Learning student.  
Built with AI-assisted development, deployed and validated on a local Windows environment. See the [project case study](docs/portfolio-case-study.md) for the engineering challenge, measured results and contribution context.

[LinkedIn](https://www.linkedin.com/in/ashvini-mali-8939b4315)
