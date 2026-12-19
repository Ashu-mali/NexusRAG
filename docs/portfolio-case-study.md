# NexusRAG
## Evidence-first AI for private document intelligence

**Project type:** AI/ML engineering · Retrieval-augmented generation · Full-stack application  
**Role:** AI/ML student; AI-assisted development, local deployment, debugging and validation  
**Stack:** Python, FastAPI, LangGraph, Ollama, Qwen2.5, Nomic embeddings, Qdrant, PostgreSQL, React, TypeScript, Tailwind CSS, Docker Compose  
**Status:** Tested portfolio application, December 2026

### Overview
NexusRAG is a locally running document assistant designed to answer questions using verifiable evidence from a user's own documents. Unlike a standard chatbot, it retrieves relevant source passages, attaches exact quotations to its claims, and distinguishes a complete answer from partial, unsupported, conflicting or uncertain evidence.

The application demonstrates retrieval engineering, structured LLM outputs, model verification, a scoped extractive answering route, authenticated workspaces and local deployment.

### The problem
People searching internal policies, research notes or reference documents need answers they can trace to a reliable source. A plausible answer alone is not enough: general-purpose language models can invent details, present a wrong interpretation confidently, or fail to distinguish a submission instruction from actual approval authority.

Three requirements guided the project:
- Make answers traceable to an exact document and passage.
- Decline questions whose answers are not supported by the uploaded material.
- Isolate each user's documents and conversation history.

### The solution
The end-to-end workflow combines keyword and semantic retrieval instead of relying on a single vector search. Documents are parsed into overlapping text chunks. Nomic embeddings provide semantic representations and BM25 scores lexical matches. Reciprocal rank fusion combines the two retrieval rankings, then a MiniLM cross-encoder reranks the shortlist.

LangGraph orchestrates four stages: prepare, search, generate and check. In the general path, Qwen2.5 returns schema-constrained claims with a source ID and verbatim quote. Exact citation validation, natural language inference (NLI), relevance checking and a final coverage review govern whether those claims are shown as an answer. When a simple, unambiguous quantity or minimum-advance-notice question matches a narrow supported grammar, an extractive path can select the precise source span before calling the LLM; the same independent grounding checks still apply.

### User experience
1. Register or sign in to a private workspace.
2. Upload a PDF, DOCX or TXT file in the knowledge base.
3. Ask a natural-language question in the assistant.
4. Inspect the answer and the source quotation, or see an explicit evidence limitation.
5. Review request and response-time statistics on the workspace evaluation screen.

### System architecture
```mermaid
flowchart LR
    UI["React + TypeScript UI"] --> API["FastAPI"]
    API --> Auth["JWT authorization"]
    Auth --> PG["PostgreSQL: documents, chunks, history"]
    Auth --> Prep["LangGraph: prepare"]
    Prep --> Search["Hybrid search"]
    PG --> Search
    Search --> BM["BM25"]
    Search --> Vec["Nomic + Qdrant"]
    BM --> RRF["Reciprocal rank fusion"]
    Vec --> RRF
    RRF --> Rank["MiniLM reranking"]
    Rank --> Route{"Direct extractive match?"}
    Route -->|Yes| Extract["Exact source span"]
    Route -->|No| LLM["Qwen structured claims"]
    Extract --> Ground["Citation + NLI + relevance"]
    LLM --> Ground
    Ground --> Check["Coverage verification"]
    Check --> UI
```

### Key engineering challenge
The initial system retrieved the right remote-work policy and generated a correct quoted answer, but the coverage reviewer inconsistently labeled it partial or conflicting. Live logs showed that the independent grounding step had already accepted the claim.

I investigated the failure through the final deployment's stage-level logs and acceptance tests. The fix was an AI-assisted refactor of the coverage architecture: narrowly scoped deterministic extraction for directly answerable quantities and minimum advance deadlines, while preserving exact quotation, NLI and relevance checks. For complicated queries or possible conflicts the system keeps the general model-based path. This is more robust for the tested question forms than relying on repeated grader calls.

### Validation and outcome
| Measured result | Outcome |
| --- | --- |
| Backend automated tests in the Windows Docker deployment | 64/64 passed |
| Live smoke checks against the synthetic policy | 9/9 passed, including repeat questions |
| Docker Compose services | 4/4 healthy |
| First quantity question, including model warm-up effects | 19.490 s |
| Warm repeat of the same quantity question | 0.893 s |
| Warm repeat of the minimum advance notice question | 0.890 s |
| Unsupported approval-authority question | Correct abstention; 34.256 s |

The live evaluation uses a small fictional policy document and disposable test data. It is not a broad accuracy benchmark, controlled latency comparison or a security certification. General LLM questions remain slower; the direct extractive route intentionally applies only to narrow single-chunk factual question types.

### Example interaction
**Question:** How many days of remote work per month may employees request?  
**Verified answer:** Employees may request up to five days of remote work per month.  
**Citation:** sample_policy.txt · Text (the exact policy sentence)

**Question:** Who approves remote work requests?  
**Outcome:** Unsupported evidence. The source identifies a submission recipient, not approval authority.

### What I learned
- Hybrid retrieval balances lexical precision and semantic similarity.
- Valid citations, entailment and question-level answerability are separate checks.
- Conservative extraction can reduce model calls for simple questions without substituting guesses for evidence.
- Tenant isolation must constrain both database queries and vector-search candidates.
- Local model performance is sensitive to warm versus cold model state.
- Automated tests with model doubles and live acceptance tests provide different evidence of system quality.

### Next steps
Broader labeled retrieval and answer-quality evaluation; improved PDF/OCR ingestion; concurrency-safe conversation updates; native graph checkpoints; production security hardening and operational monitoring.

### Portfolio card (short copy)
**NexusRAG — Hybrid RAG with Citation Grounding**  
A local AI document assistant using hybrid search, neural reranking, source-quote verification and authenticated workspaces. Tested with 64 automated backend tests and 9 live smoke checks on a synthetic policy dataset.

### Resume bullet
Developed and deployed an AI-assisted local RAG document assistant using BM25/RRF, Qdrant, LangGraph, citation verification and FastAPI; validated 64 backend tests and nine live smoke checks on synthetic policy documents.

### Suggested visual evidence
Add genuine screenshots of the working knowledge base, source-cited complete answer and evaluation page. Capture only synthetic demo data and hide account details. Do not use an earlier uncertain-answer screenshot as evidence of the final successful result.
