The security review for `CR-003` (Duplicate Registration Bug) is complete.

### Deterministic Scanner Results
- **secret_scan**: PASS (no secrets detected)
- **sast_builtin**: PASS (no high/medium issues)
- **semgrep**: UNAVAILABLE
- **pip-audit**: UNAVAILABLE

### Security Findings
No security findings were identified. The implementation correctly addresses the duplicate registration bug by:
1.  Modifying the database schema in `campusflow/repository.py` to include a `UNIQUE(event_id, user_id)` constraint on the `registrations` table. This provides a robust defense-in-depth against race conditions or logic errors.
2.  Adding an explicit application-level check in `CampusFlowService.register` in `campusflow/service.py` to prevent duplicate registrations and raising a new `DuplicateRegistrationError`.
3.  Updating the regression test in `tests/product/test_known_gaps.py` to verify that duplicate registration is now rejected.

The code remains consistent with the requirement that business rules reside in the `Service` layer, and the changes do not introduce new vulnerabilities related to authz, injection, or data exposure.

### Context Used
- `campusflow/errors.py`
- `campusflow/repository.py`
- `campusflow/service.py`
- `tests/product/test_known_gaps.py`
- `runs/CR-003/00-change-request.md`
- `docs/REQUIREMENTS.md`

```json
{
  "scanner_results": [
    {"tool": "secret_scan", "status": "PASS", "high": 0, "medium": 0, "low": 0},
    {"tool": "sast_builtin", "status": "PASS", "high": 0, "medium": 0, "low": 0},
    {"tool": "semgrep", "status": "UNAVAILABLE", "high": 0, "medium": 0, "low": 0},
    {"tool": "pip-audit", "status": "UNAVAILABLE", "high": 0, "medium": 0, "low": 0}
  ],
  "findings": [],
  "context_used": [
    "campusflow/errors.py",
    "campusflow/repository.py",
    "campusflow/service.py",
    "tests/product/test_known_gaps.py",
    "runs/CR-003/00-change-request.md",
    "docs/REQUIREMENTS.md"
  ]
}
```