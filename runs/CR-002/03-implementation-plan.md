The implementation plan for `CR-002` involves adding `AuthorizationError` to `campusflow/errors.py`, updating `CampusFlowService` to handle `update_event` with authorization checks, adding the corresponding method in `SQLiteCampusFlowRepository` to perform the update, and exposing the new functionality in `campusflow/api.py` with proper HTTP mapping.

### Scope
- **In**: `AuthorizationError` definition, `update_event` method in `CampusFlowService`, database update capability in `SQLiteCampusFlowRepository`, `PATCH /events/{event_id}` endpoint in `api.py`.
- **Out**: Changing existing business rules other than adding the `update_event` capability, modifying non-event related API/Service logic.

### Implementation Tasks
- **TASK-1**: Update `campusflow/errors.py` to add `AuthorizationError`.
- **TASK-2**: Update `campusflow/repository.py` to add `update_event(event_id, title, capacity)`. Ensure the method updates the `events` table.
- **TASK-3**: Update `campusflow/service.py` to add `update_event(event_id, actor_id, actor_role, title, capacity)`. Implement the business rule: `actor_role == 'ADMIN'` or `actor_id == event.owner_id`. Raise `AuthorizationError` if not authorized.
- **TASK-4**: Update `campusflow/api.py` to add `PATCH /events/{event_id}`. Map `AuthorizationError` to HTTP 403.

### Tests to Add or Change
- `tests/product/test_service.py`: Add `test_update_event_as_owner`, `test_update_event_as_admin`, `test_update_event_as_non_owner_fails`, `test_update_event_as_anonymous_fails`, `test_update_event_invalid_capacity`.
- `tests/product/test_api.py`: Add integration tests covering the new `PATCH` endpoint and 403 error mapping.

### Existing Tests in Conflict
- None.

### Architecture Constraints
- NFR-01: Business rules live in `CampusFlowService`.
- NFR-02: All business-rule changes require automated tests.

### Security Considerations
- Authorization enforced at the service level (`actor_id` vs `event.owner_id`).
- Never trust client-supplied `owner_id`.
- `AuthorizationError` mapped to 403 Forbidden.

### Verification Commands
- `pytest tests/product/test_service.py`
- `pytest tests/product/test_api.py`

### Assumptions & Open Questions
- Assumption: The system has a way to identify an "ADMIN" (via `actor_role`).
- Assumption: `update_event` is transactional (zero partial mutation).

### Context Used
- `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
- `runs/CR-002/00-change-request.md`
- `runs/CR-002/02-human-requirement-decision.md`
- `campusflow/errors.py`, `campusflow/service.py`, `campusflow/repository.py`, `campusflow/api.py`, `tests/product/test_service.py`

```json
{
  "scope": {
    "in": [
      "campusflow/errors.py",
      "campusflow/repository.py",
      "campusflow/service.py",
      "campusflow/api.py"
    ],
    "out": [
      "Any other existing business logic."
    ]
  },
  "tasks": [
    {
      "id": "TASK-1",
      "description": "Add AuthorizationError to campusflow/errors.py.",
      "files": ["campusflow/errors.py"],
      "covers": ["AC-CR002.3", "AC-CR002.4"]
    },
    {
      "id": "TASK-2",
      "description": "Add update_event to SQLiteCampusFlowRepository.",
      "files": ["campusflow/repository.py"],
      "covers": ["AC-CR002.1", "AC-CR002.2"]
    },
    {
      "id": "TASK-3",
      "description": "Implement update_event in CampusFlowService with authorization logic.",
      "files": ["campusflow/service.py"],
      "covers": ["AC-CR002.1", "AC-CR002.2", "AC-CR002.4"]
    },
    {
      "id": "TASK-4",
      "description": "Expose PATCH /events/{event_id} in api.py and handle AuthorizationError.",
      "files": ["campusflow/api.py"],
      "covers": ["AC-CR002.3", "AC-CR002.4"]
    }
  ],
  "tests_to_add_or_change": [
    {
      "test": "tests/product/test_service.py:test_update_event_as_owner",
      "reason": "Verify owner can update.",
      "covers": ["AC-CR002.1"]
    },
    {
      "test": "tests/product/test_service.py:test_update_event_as_admin",
      "reason": "Verify admin can update.",
      "covers": ["AC-CR002.2"]
    },
    {
      "test": "tests/product/test_service.py:test_update_event_unauthorized",
      "reason": "Verify unauthorized user receives error.",
      "covers": ["AC-CR002.3"]
    }
  ],
  "existing_tests_in_conflict": [],
  "architecture_constraints": [
    "NFR-01: Business rules in Service.",
    "NFR-02: Automated tests required."
  ],
  "security_considerations": [
    "Authorization enforced server-side.",
    "Never trust client-supplied owner_id.",
    "Map AuthorizationError to 403 Forbidden."
  ],
  "verification_commands": [
    "pytest tests/product/test_service.py",
    "pytest tests/product/test_api.py"
  ],
  "assumptions": [
    "User authentication identity (actor_id, actor_role) is provided by the API layer."
  ],
  "open_questions": [],
  "context_used": [
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "runs/CR-002/00-change-request.md",
    "runs/CR-002/02-human-requirement-decision.md",
    "campusflow/errors.py",
    "campusflow/service.py",
    "campusflow/repository.py",
    "campusflow/api.py",
    "tests/product/test_service.py"
  ]
}
```