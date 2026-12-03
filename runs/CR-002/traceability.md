# Traceability — CR-002

Requirement → Task → Code → Test → Finding → Human decision.

| Requirement / AC | Task | Code | Test | Finding | Human decision |
|---|---|---|---|---|---|
| AC-CR002.1 | TASK-2, TASK-3 | campusflow/service.py, campusflow/repository.py | tests/product/test_service.py:test_update_event_as_owner, tests/product/test_cr002_api.py:test_api_update_event_as_owner | — | — |
| AC-CR002.2 | TASK-2, TASK-3 | campusflow/service.py, campusflow/repository.py | tests/product/test_service.py:test_update_event_as_admin, tests/product/test_cr002_api.py:test_api_update_event_as_admin | RF-1 | ACCEPTED |
| AC-CR002.3 | TASK-1, TASK-3, TASK-4 | campusflow/errors.py, campusflow/service.py, campusflow/api.py | tests/product/test_service.py:test_update_event_as_non_owner_fails, tests/product/test_service.py:test_update_event_as_anonymous_fails, tests/product/test_cr002_api.py:test_api_update_event_unauthorized | RF-1 | ACCEPTED |
| AC-CR002.4 | TASK-1, TASK-3, TASK-4 | campusflow/service.py, campusflow/errors.py, campusflow/api.py | tests/product/test_service.py:test_update_event_as_owner, tests/product/test_service.py:test_update_event_as_admin, tests/product/test_service.py:test_update_event_as_non_owner_fails | — | — |

## Findings and human decisions (all review rounds)

| Round | Finding | Source | Severity | File | Human decision |
|---|---|---|---|---|---|
| 2 | RF-1 | Reviewer | MUST_FIX | campusflow/service.py | ACCEPTED |
