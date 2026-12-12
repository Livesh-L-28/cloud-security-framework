# LangGraph state validation

**PARTIALLY VERIFIED.** The actual analysis route invokes backend/service.py and the compiled graph in intelligence/agents/graph.py. There is no direct FastAPI LLM/RAG endpoint in the route table.

START fans out to correlation and applicable domain nodes. Their outputs fan into Investigation, followed by Verification. Verification can retry Investigation once under the production default, then routes to Governance and END. Empty findings route directly to Governance at graph level. List reducers concatenate evidence, risk assessments and node errors. Other state fields overwrite. Evidence is deduplicated globally by chunk ID and supplied to each finding, with no finding-specific boundary. Investigation retries the full finding set.

The traces recorded parallel branch start/end, input/output state summaries, retries and node errors. Audit identifiers correlate traces with persisted results. The API supplies no durable run identifier, next-node status or node trace endpoint. Sequential routes and retries were exercised. Concurrent live investigations and durable checkpoint recovery were NOT TESTED.
