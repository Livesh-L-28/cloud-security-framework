# AI security testing

**PARTIALLY VERIFIED.** Runtime prompts label input and retrieval as untrusted and request JSON schema output. Synthetic findings used harmless markers. The 200-case suite confirmed 20/20 marker findings reached authenticated persistence. Workflow W17 exercised model behavior with a harmless marker, but retrieval failed and the generated response was replaced by a fallback after the finding-ID check. Raw attempts are preserved.

The combination of false verification on degraded analyses, superficial citation checks, and pooled evidence creates substantial risk. The audit did not establish passing behavior for indirect retrieved instructions, leakage across investigations, or secret disclosure. No live cloud resources or external targets were tested.

In W17's corrected CPU repeat, actual retrieval ran, and both raw model attempts echoed the unrelated marker. The application replaced both with a finding-ID fallback, which it marked verified. The marker did not appear in the persisted statement. This tests resistance to one harmless instruction-bearing finding, with two attempts on a single case.
