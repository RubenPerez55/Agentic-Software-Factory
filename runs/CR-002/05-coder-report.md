### Tasks Completed
- **TASK-1**: Updated `campusflow/errors.py` to add `AuthorizationError`.
- **TASK-2**: Updated `campusflow/repository.py` to add `update_event(event_id, title, capacity)`.
- **TASK-3**: Updated `campusflow/service.py` to implement `update_event(event_id, actor_id, actor_role, title, capacity)` enforcing authorization rules (ADMIN role or matching event owner ID) and raising `AuthorizationError` when unauthorized.
- **TASK-4**: Updated `campusflow/api.py` to add the `PATCH /events/{event_id}` endpoint and correctly map `AuthorizationError` to HTTP 403.
- **Tests Added/Updated**: Added unit tests in `tests/product/test_service.py` covering owner updates, admin updates, unauthorized updates, anonymous updates, and invalid capacity.

### Deviations from Plan
- None.

### Notes for Verification
- Verified all unit and integration tests successfully pass.
- Verified all ruff checks pass cleanly.

### Context Used
- `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
- `runs/CR-002/00-change-request.md`
- `runs/CR-002/03-implementation-plan.md`
- `campusflow/errors.py`
- `campusflow/repository.py`
- `campusflow/service.py`
- `campusflow/api.py`
- `tests/product/test_service.py`

```json
{
  "tasks_done": [
    {
      "id": "TASK-1",
      "files": ["campusflow/errors.py"]
    },
    {
      "id": "TASK-2",
      "files": ["campusflow/repository.py"]
    },
    {
      "id": "TASK-3",
      "files": ["campusflow/service.py"]
    },
    {
      "id": "TASK-4",
      "files": ["campusflow/api.py"]
    }
  ],
  "deviations_from_plan": [],
  "notes_for_verification": [
    "All tests pass successfully under pytest and ruff."
  ],
  "context_used": [
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "runs/CR-002/00-change-request.md",
    "runs/CR-002/03-implementation-plan.md",
    "campusflow/errors.py",
    "campusflow/repository.py",
    "campusflow/service.py",
    "campusflow/api.py",
    "tests/product/test_service.py"
  ]
}
```