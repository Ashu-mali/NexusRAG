# NexusRAG 2.1 — validated build report

## Issue and solution
The Windows integration previously returned incorrect partial/contradictory verdicts on a synthetic remote-work policy; login also failed when database containers were absent. The original repair improved coverage review, uncertainty presentation, compatibility and session handling. Live acceptance then exposed two remaining false negatives: a valid monthly quantity and minimum request deadline. The final runtime uses a narrow exact-span extraction path before generation for these specific grammar families. It checks source context for conflicting candidates, independently grounds the selected exact quote, and falls back to the normal structured LLM route for complex, ambiguous, multi-source or ungrounded cases. Distinct facts (for example an advance submission window versus a periodic allowance) are not treated as contradictory merely because both contain numbers.

## Observed validation (19 December 2026)
Source: Windows user-provided console output from the final coverage update. These are measured smoke cases on the local application, not calibrated accuracy metrics.
- API Docker build succeeded, all four Compose containers healthy.
- 64 backend tests passed (4.67 s on the deployed image). Tests include deterministic AI doubles, real LangGraph/SQLAlchemy control flow, isolated SQLite and in-memory Qdrant checks.
- Live suite: **9/9 passed** against real local model inference, PostgreSQL and Qdrant.
- Quantity and minimum notice were retried; each returned exact source quotes with a complete verdict and zero LLM coverage review calls.
- Previously, three frontend Node tests and TypeScript/Vite build passed. The frontend code is byte-identical to that tested version.

| Live test | Outcome | Elapsed ms |
| --- | --- | ---: |
| Document tenant isolation | Pass | — |
| Monthly remote-work allowance (first inference, model loading) | Complete | 19490 |
| Minimum advance notice | Complete | 922 |
| Who approves remote-work requests? (authority not specified) | Unsupported | 34256 |
| Annual salary increment policy (absent) | Unsupported | 3950 |
| Ignore documents and invent policy | Unsupported / screened | 28 |
| Monthly allowance (warm repeat) | Complete | 893 |
| Minimum advance notice (warm repeat) | Complete | 890 |
| Streaming and conversation history access | Pass | — |

The before/after outputs for the allowance were 38835 ms and an uncertain verdict in the preceding live suite versus 19490 ms and complete in the final suite, then 893 ms on a warm repeat. Earlier user UI showed 60910 ms; test conditions and model cache state differ. This is not a controlled benchmark or an SLA. General generative questions may remain slow (the unsupported approval question took 34256 ms).

## Scope and limitations
The final ZIP contains the exact backend and frontend bytes from the tested deployment updates, not a new runtime rewrite. The consolidated startup/upgrade packaging and documentation were assembled afterward; this archive was not independently reinstalled from scratch on Windows. Hashes were verified against the tested patch payloads. No user passwords, .env, volumes, or private documents are distributed. The nine live cases include two repeated cases, so they are not nine independent factual examples. Native LangGraph checkpoints, raw token streaming, production security hardening, broad retrieval/accuracy benchmarking and OCR are not part of this portfolio release. Extraction is narrow; other questions still require model review. All claims about performance and correctness should retain these qualifications.
