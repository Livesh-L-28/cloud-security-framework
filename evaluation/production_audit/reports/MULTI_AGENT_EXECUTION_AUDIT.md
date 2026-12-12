# Multi-agent execution audit

**FAIL** for baseline reliability. **PARTIALLY VERIFIED** for routing. The service compiles and invokes a six-node LangGraph, and only Investigation invokes an LLM. Evidence is in ../agent_traces/nodes.jsonl and ../raw_responses/.

| Node | Reads | Writes and dependency |
|---|---|---|
| Cloud | findings | AWS findings, risk assessments, AWS-filtered retrieval and errors |
| API | findings | API findings, risk assessments, OWASP-filtered retrieval and errors |
| Threat Correlation | findings | incidents, NetworkX graph and graph summary |
| Investigation | findings, retrieved evidence, retry state | Ollama investigations or fallbacks, errors and retry counter |
| Verification | findings, investigations, retrieved evidence | aggregate verification and issues using deterministic checks |
| Governance | findings, risk, incidents and verification | deterministic decisions with execution disabled |

All six applicable nodes ran on W01 through FastAPI. Correlation produced a persisted incident. The API finding fell back after its generated ID was missing. W02 terminated the backend during mixed retrieval with an Apple Metal assertion. An initial CPU continuation recorded embedding import failures from the audit harness override. After correcting device selection, the 20-case CPU repeat completed with zero retrieval errors. Eighteen cases produced real model output, ten of those still included a fallback, and two intentionally disabled the model or service. All twenty returned positive verification. The Metal crash remains the automatic-device baseline outcome. Investigation does not include the graph or incident records in its prompt. Governance uses incident membership to elevate remediation impact.
