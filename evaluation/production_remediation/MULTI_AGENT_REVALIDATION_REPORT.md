# Multi-agent revalidation

The real FastAPI, LangGraph, SQLite and Ollama path ran all ten smoke and all twenty workflow cases, followed by the five recovery cases. The raw output includes persisted terminal statuses, governance decisions, latencies and per-finding issues. Trace records identify agent, timestamp, state keys, output keys and errors. Raw Ollama captures include the model request, structured schema, locally retrieved evidence and returned content.

Finding-scoped evidence flows from the two domain branches to the original Investigation and Verification nodes. Governance makes a per-finding decision using its terminal state, while the response also provides an aggregate verification gate. Model unavailable, service unavailable, timeout and retrieval defects are intentional negative scenarios. All integrations use synthetic findings. AWS discovery, live remediation and upstream API ML detection remain outside the tests.

The twenty workflow cases persisted 27 finding outcomes. Three were VERIFIED, three were INSUFFICIENT_EVIDENCE, nineteen were RETRY_EXHAUSTED, and the two deliberate Ollama outages were FAILED. No unverified finding had actionable approval. Overall case verification stayed false when a mixed case included even one unverified finding.
