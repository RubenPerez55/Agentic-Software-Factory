# Human Gate Decision — Clarification (CR-002)

- **Decision:** `APPROVED`
- **By:** Hector Castro
- **Role:** Product Owner
- **Recorded at:** 2026-12-03T01:33:35+00:00
- **Reason / Notes:** PO clarification: Add CampusFlowService.update_event(event_id, actor_id, actor_role, title, capacity) allowing modification of title and capacity (>0). Only allowed if actor_role == 'ADMIN' or actor_id == stored event.owner_id from repository (never trust client-supplied owner_id). If actor_id is empty or unauthorized, raise AuthorizationError (defined in campusflow/errors.py, mapped to HTTP 403 in campusflow/api.py) with zero partial mutation.

```json
{
  "change_id": "CR-002",
  "gate": "clarification",
  "decision": "APPROVED",
  "by": "Hector Castro",
  "role": "Product Owner",
  "reason": "PO clarification: Add CampusFlowService.update_event(event_id, actor_id, actor_role, title, capacity) allowing modification of title and capacity (>0). Only allowed if actor_role == 'ADMIN' or actor_id == stored event.owner_id from repository (never trust client-supplied owner_id). If actor_id is empty or unauthorized, raise AuthorizationError (defined in campusflow/errors.py, mapped to HTTP 403 in campusflow/api.py) with zero partial mutation.",
  "recorded_at": "2026-12-03T01:33:35+00:00"
}
```
