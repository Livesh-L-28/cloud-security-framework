## Feature Description
<!-- Summarize what this PR implements or fixes. -->

## Developer / Member
- [ ] Member 1 (`feature/aws-scanner`)
- [ ] Member 2 (`feature/api-security`)
- [ ] Member 3 (`feature/ai-intelligence`)

## Related Module
<!-- e.g., intelligence/rag, intelligence/threat_intelligence, aws_scanner, api_security -->

## Files Changed
<!-- List key files added or modified. -->

## Validation Performed
- [ ] `PYTHONPATH=. pytest -m "not integration" -v` passed
- [ ] `ruff check .` passed

### Ruff Result
<!-- Paste `ruff check .` output -->

### Test Result
<!-- Paste pytest summary -->

## Integration Impact & Breaking Changes
- [ ] Changes shared `FindingInput` or `SecurityAnalysis` schema (requires all-member review)
- [ ] No breaking changes

## Security Considerations
- [ ] Confirmed no `.env`, AWS keys, tokens, or secrets are included
- [ ] Confirmed no generated binary indexes or model weights are included

## Reviewer Checklist
- [ ] Code is modular, typed, and follows project conventions
- [ ] Tests cover new behavior and edge cases
- [ ] Target branch is `integration` (or `main` for release PRs only)
