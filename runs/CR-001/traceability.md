# Traceability — CR-001

Requirement → Task → Code → Test → Finding → Human decision.

| Requirement / AC | Task | Code | Test | Finding | Human decision |
|---|---|---|---|---|---|
| AC-CR001.1 | TASK-1 / TASK-2 | campusflow/service.py, campusflow/repository.py | test_register_when_space_is_available, test_baseline_behavior_regression | — | ACCEPTED |
| AC-CR001.2 | TASK-1 / TASK-2 | campusflow/service.py, campusflow/repository.py | test_registration_waitlisted_when_event_full | — | ACCEPTED |
| AC-CR001.3 | TASK-1 / TASK-2 | campusflow/repository.py | test_waitlist_fifo_order | — | ACCEPTED |
| AC-CR001.4 | TASK-2 | campusflow/service.py | test_cancellation_promotes_first_waiting_user, test_promotion_cascade_after_multiple_cancellations | — | ACCEPTED |
| AC-CR001.5 | TASK-1 / TASK-2 / TASK-3 | campusflow/service.py | test_baseline_behavior_regression | — | ACCEPTED |

## Findings and human decisions (all review rounds)

No findings were reported in any review round.
