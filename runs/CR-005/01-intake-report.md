# Intake Report: CR-005 — Priority Access

## Requested Outcome
Implement a priority waitlist mechanism for events where users with the `STAFF` role are prioritized over `STUDENT` users, while maintaining FIFO order within each group.

## Affected Requirements
- **FR-03 (Registration):** Must be updated to integrate the priority waitlist logic defined in CR-005.
- **AC-03.3 (Full Capacity):** Implicitly modified to move from simple rejection to a priority-ordered waitlist system.

## Acceptance Criteria
1.  **Waitlist Priority:** Users with the `STAFF` role must be granted priority placement in the waitlist of any full event.
2.  **Grouping:** `STAFF` users are promoted before `STUDENT` users.
3.  **Ordering:** Strict FIFO order must be maintained within each user group (`STAFF` vs `STUDENT`).
4.  **Scope Limitation:** Priority only applies to the waitlist; `ACTIVE` participants are never displaced.
5.  **Security:** User roles must be derived from trusted server-side state; client-provided roles must be ignored to prevent privilege escalation.

## Likely Repository Areas
- `campusflow/domain.py`: May require updates to the `User` or `Registration` entity to reflect roles and waitlist status.
- `campusflow/service.py`: Central location for registration logic, waitlist management, and priority sorting.
- `campusflow/repository.py`: Likely requires updates to handle persistent storage and retrieval of waitlist entries with priority information.

## Ambiguities
- **User Role Storage:** The current codebase schema is not inspected, so it is unclear if the `User` entity already supports a `role` field.
- **Schema Migration:** Confirming if a database migration is required to store user roles or waitlist metadata.

## Conflicts
- **CR-001 (Waitlist):** CR-005 explicitly modifies the waitlist behavior established by CR-001. Implementation must ensure compatibility with the existing waitlist structure.

## Context Used
- `docs/REPO_MAP.md`
- `runs/CR-005/00-change-request.md`
- `docs/REQUIREMENTS.md`
- `docs/SPEC.md`
- `docs/ARCHITECTURE.md`
- `runs/CR-005/02-human-requirement-decision.md`

## Recommendation
`PROCEED`

```json
{
  "requested_outcome": "Implement priority waitlist system for full events where STAFF are prioritized over STUDENT users, maintaining FIFO order within groups and using trusted server-side roles.",
  "affected_requirements": [
    "FR-03",
    "AC-03.3"
  ],
  "acceptance_criteria": [
    "STAFF users receive priority in waitlists over STUDENT users.",
    "Strict FIFO order is maintained within the STAFF group and within the STUDENT group.",
    "Priority does not affect existing active participants.",
    "User roles must be fetched from server-side trusted state, not client input."
  ],
  "likely_areas": [
    "campusflow/domain.py",
    "campusflow/service.py",
    "campusflow/repository.py"
  ],
  "ambiguities": [
    {
      "question": "Is there an existing storage mechanism for user roles in the repository/domain entities?",
      "why_it_matters": "The implementation requires trusted role data; if it doesn't exist, schema changes are needed."
    }
  ],
  "conflicts": [
    {
      "item": "Waitlist logic (CR-001)",
      "evidence": "CR-005 updates the waitlist behavior established by CR-001; must ensure the new priority logic integrates correctly with the existing waitlist architecture."
    }
  ],
  "context_used": [
    "docs/REPO_MAP.md",
    "runs/CR-005/00-change-request.md",
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "runs/CR-005/02-human-requirement-decision.md"
  ],
  "recommendation": "PROCEED"
}
```