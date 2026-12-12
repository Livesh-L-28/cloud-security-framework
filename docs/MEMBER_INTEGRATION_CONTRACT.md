# Member Integration Contract (Phase 8)

## Branch Status
- **Member 1 (`feature/aws-scanner`)**: `0` commits ahead of `integration` (`ea681b3`) — **BLOCKED**
- **Member 2 (`feature/api-security`)**: `0` commits ahead of `integration` (`ea681b3`) — **BLOCKED**
- **Member 3 (`feature/ai-intelligence` / `integration`)**: Complete.

## Required Finding Contract (`FindingInput` / `POST /api/findings`)
Member 1 and Member 2 must emit findings conforming to:
- `finding_id`: `str`
- `source`: `"AWS"` | `"API"`
- `resource_id`: `str`
- `resource_type`: `str`
- `finding_type`: `str`
- `severity`: `"LOW"` | `"MEDIUM"` | `"HIGH"` | `"CRITICAL"`
- `description`: `str`
- `confidence`: `float` (`0.0`–`1.0`)
- `timestamp`: ISO-8601 `datetime`
- `evidence`: `dict[str, Any]`
