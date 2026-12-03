This Change Request (CR-002) requires the implementation of authorization logic for modifying events in the `CampusFlowService`.

### Requested Outcome
Add a new method `update_event(event_id, actor_id, actor_role, title, capacity)` to `CampusFlowService` to enable authorized event modification (title/capacity updates).

### Affected Requirements
- **FR-01**: Events (Capacity > 0)
- **CR-002**: Event Modification Authorization
- **NFR-01**: Service-based business rules

### Acceptance Criteria
- **AC-CR002.1**: Event owner can modify their own event.
- **AC-CR002.2**: Administrator can modify any event.
- **AC-CR002.3**: Non-authorized users receive an explicit authorization failure.
- **AC-CR002.4**: Authorization is enforced in `CampusFlowService`.
- **PO Clarification**: `update_event` requires `actor_id` and `actor_role`. Authorized if `actor_role == 'ADMIN'` or `actor_id == event.owner_id` (retrieved from repository). Unauthorized attempts or missing `actor_id` must raise `AuthorizationError` (to be added to `campusflow/errors.py` and mapped to HTTP 403 in `campusflow/api.py`).

### Likely Repository Areas
- `campusflow/errors.py`: Add `AuthorizationError`.
- `campusflow/service.py`: Implement `update_event` logic.
- `campusflow/repository.py`: Add `update_event` method.
- `campusflow/api.py`: Expose the new endpoint (e.g., `PATCH /events/{event_id}`) and map `AuthorizationError` to 403.

### Ambiguities
- None (PO clarification provided sufficient detail on role-based authorization and implementation steps).

### Conflicts
- None identified.

### Context Used
- `docs/REPO_MAP.md`
- `runs/CR-002/00-change-request.md`
- `runs/CR-002/02-human-requirement-decision.md`
- `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
- `campusflow/service.py`, `campusflow/repository.py`, `campusflow/errors.py`, `campusflow/api.py`

### Recommendation
`PROCEED`

```json
{
  "requested_outcome": "Add update_event(event_id, actor_id, actor_role, title, capacity) to CampusFlowService to allow authorized modifications of events.",
  "affected_requirements": [
    "FR-01",
    "CR-002",
    "NFR-01"
  ],
  "acceptance_criteria": [
    "AC-CR002.1: owner can modify own event.",
    "AC-CR002.2: administrator can modify any event.",
    "AC-CR002.3: another normal user receives clear authorization failure.",
    "AC-CR002.4: authorization is enforced in Service, not only API.",
    "PO Clarification: Implement AuthorizationError, update logic in Service, ensure zero partial mutation on failure."
  ],
  "likely_areas": [
    "campusflow/errors.py",
    "campusflow/service.py",
    "campusflow/repository.py",
    "campusflow/api.py"
  ],
  "ambiguities": [],
  "conflicts": [],
  "context_used": [
    "docs/REPO_MAP.md",
    "runs/CR-002/00-change-request.md",
    "runs/CR-002/02-human-requirement-decision.md",
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "campusflow/service.py",
    "campusflow/repository.py",
    "campusflow/errors.py",
    "campusflow/api.py"
  ],
  "recommendation": "PROCEED"
}
```