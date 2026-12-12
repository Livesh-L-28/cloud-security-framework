# LLM fallback root causes

In all three false-positive smoke cases, recorded Llama outputs omitted the finding identifier. The baseline schema accepted a nullable default and the application rejected those outputs later. Workflow examples also had unknown citation IDs, missing retrieval dependencies and actual model/service faults. Those remain distinct from valid generation which fails semantic verification.

The generation schema now requires the explicit finding ID for finding analysis. Server-side validation still rejects mismatches and malformed citation IDs. Evidence is scoped to one finding. Retrieval failures stop inference, while insufficient or unsupported content can remain available for manual review under its unverified lifecycle. Raw output retry exhaustion and verifier rejection now remain visible.

The ten repeated smoke cases yielded model outputs and reached semantic retry exhaustion. None was accepted by verification. This result improves safety and shows the limited coverage of exact evidence acceptance. The raw outputs and per-case checks are retained. The release gate requires broader independent factual and semantic validation.

The corrected audit baseline logged thirteen finding-ID failures and one invalid citation across the inference-enabled workflow cases with fallbacks. In the new workflow, eighteen inference-enabled cases recorded zero technical fallback errors. The two deliberate runtime outage cases still fell back and were correctly unverified. Raw required-fact coverage remained 5/10 under the recorded smoke rubric, and all ten smoke findings remained unverified. Details are in fallback_cause_matrix.json and smoke_required_facts_after.tsv.
