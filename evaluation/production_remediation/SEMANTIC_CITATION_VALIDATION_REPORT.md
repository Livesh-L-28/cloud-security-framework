# Semantic citation validation

The verification path checks document membership, exact trusted metadata, claim provenance, structured evidence consistency, direct passage support and recommendation policy. Each observed claim must match the finding. Source guidance cannot establish customer outcomes. Token overlap is used only to distinguish unrelated citations from weakly related text. It contributes no positive evidence.

A frozen 170-pair fixture grid contains 40 supported, 40 unsupported, 30 contradicted, 40 insufficient and 20 irrelevant-citation labels. The original classifier falsely accepted 66/130 negatives. The revised classifier accepted 0/130 and recovered 40/40 positives on this grid. The raw outputs include per-class precision, recall and F1. This fixture primarily tests typed booleans, wrong values, absent values, high-impact statements and clearly unrelated citations. Its perfect classification does not establish general entailment.

The conservative quotation gate avoids model cost and attribution ambiguity. Cross-encoder relevance remains useful for ranking only. Paraphrase-level entailment through an independent NLI model was considered but lacks a calibrated local evaluation. The verifier abstains on those claims today. The ten previous citation records are replayed individually in prior_citation_replay.json.

The archived natural-language replay shows the coverage cost directly. The revised gate accepted 0/17 independently reviewed supported paraphrases and 0/11 reviewed non-supported claims. Nine previously irrelevant citation entries remained unused. The one relevant archived citation also did not have an exact matching quotation and was withheld.

The service now also rejects an Amazon S3 source attached to a non-S3 finding, even when the generated guidance quotes the source exactly. A targeted regression covers an RDS finding paired with a duly identified S3 passage.
