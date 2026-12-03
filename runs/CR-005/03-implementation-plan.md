The objective of `CR-005` is to implement a priority waitlist mechanism where `STAFF` users are prioritized over `STUDENT` users, maintaining strict FIFO order within each group. As per the accepted product requirement, this priority only applies to the waitlist and must not affect `ACTIVE` participants. Importantly, user roles are assumed to be fetched from a trusted server-side source.

### Implementation Plan — CR-005 (Priority Access)

#### Scope
*   **In:**
    *   Update `Registration` domain model to track `status` and include `user_role`.
    *   Update repository schema to support `status` and `user_role` in the `registrations` table.
    *   Implement priority logic in `CampusFlowService.register` (inserting into waitlist with priority).
    *   Implement promotion logic in `CampusFlowService.cancel` (promoting the highest priority waitlist entry).
*   **Out:**
    *   Modifications to `ACTIVE` participant behavior.
    *   Direct assignment of user roles via API input (roles must be fetched from internal trusted service).

#### Tasks
*   **TASK-1: Domain Model & Schema Update**
    *   Files: `campusflow/domain.py`, `campusflow/repository.py`
    *   AC: Add `status` (enum or string) and `role` (string) to `Registration`. Update `SQLiteCampusFlowRepository._create_schema` to include `status` and `user_role` in `registrations` table.
*   **TASK-2: Service Layer Priority Logic**
    *   Files: `campusflow/service.py`
    *   AC: Modify `register` to correctly calculate priority (assign `status='WAITLISTED'` if full, setting order based on `role` and `id`). Modify `cancel` to ensure that when an `ACTIVE` spot opens, the highest-priority (STAFF before STUDENT) + FIFO order user is promoted.
*   **TASK-3: Integration & Testing**
    *   Files: `tests/product/test_service.py`
    *   AC: Add tests verifying that `STAFF` registrations jump ahead of `STUDENT` registrations in the waitlist, while maintaining FIFO within each group.

#### Tests to Add or Change
*   `test_waitlist_priority_staff_over_student`: Verify `STAFF` is prioritized over `STUDENT` in a full event.
*   `test_waitlist_fifo_within_group`: Verify that multiple `STAFF` users follow FIFO, and multiple `STUDENT` users follow FIFO.
*   `test_promotion_respects_priority`: Verify that when an `ACTIVE` participant leaves, the highest priority user (STAFF, then FIFO) is promoted.

#### Existing Tests in Conflict
*   `test_registration_rejects_when_event_is_full` (in `tests/product/test_service.py`): Replaced/extended to verify that registration results in a `WAITLISTED` state rather than rejection (per CR-001 integration and CR-005).

#### Architecture Constraints
*   Ensure business logic remains in `CampusFlowService`.
*   Maintain `API -> Service -> Repository` dependency flow.

#### Security Considerations
*   User roles MUST be retrieved via a internal service call or trusted provider; they must never be accepted from request bodies or parameters.

#### Verification Commands
*   `pytest tests/product/` (Must pass all existing and new tests).

#### Assumptions & Open Questions
*   Assumes a mechanism exists or can be added to retrieve `user_role` securely.
*   Assumes `Registration` ID remains a valid proxy for FIFO insertion order.

#### Context Used
*   `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
*   `campusflow/domain.py`, `campusflow/service.py`, `campusflow/repository.py`
*   `tests/product/test_service.py`
*   `runs/CR-005/00-change-request.md`, `runs/CR-005/02-human-requirement-decision.md`
*   `runs/CR-001/03-implementation-plan.md` (for waitlist context)

```json
{
  "scope": {
    "in": [
      "Update Registration domain model to include status and role",
      "Update Repository schema for status and role",
      "Implement priority waitlist registration logic",
      "Implement priority promotion logic"
    ],
    "out": [
      "Modifying ACTIVE participant behavior",
      "Accepting user roles from client input"
    ]
  },
  "tasks": [
    {
      "id": "TASK-1",
      "description": "Update domain model and DB schema to store registration status and user role.",
      "files": ["campusflow/domain.py", "campusflow/repository.py"],
      "covers": ["Domain Model & Schema Update"]
    },
    {
      "id": "TASK-2",
      "description": "Implement service logic for priority waitlisting and priority-based promotion.",
      "files": ["campusflow/service.py"],
      "covers": ["Service Layer Priority Logic"]
    },
    {
      "id": "TASK-3",
      "description": "Add tests to verify priority and FIFO rules.",
      "files": ["tests/product/test_service.py"],
      "covers": ["Integration & Testing"]
    }
  ],
  "tests_to_add_or_change": [
    {
      "test": "test_waitlist_priority_staff_over_student",
      "reason": "Verify STAFF is prioritized over STUDENT in full event waitlist.",
      "covers": ["Waitlist Priority", "Grouping"]
    },
    {
      "test": "test_waitlist_fifo_within_group",
      "reason": "Verify strict FIFO order within groups.",
      "covers": ["Ordering"]
    },
    {
      "test": "test_promotion_respects_priority",
      "reason": "Verify promotion logic follows priority rules.",
      "covers": ["Waitlist Priority"]
    }
  ],
  "existing_tests_in_conflict": [
    {
      "test": "tests/product/test_service.py:test_registration_rejects_when_event_is_full",
      "proposal": "Update to assert WAITLISTED status instead of CapacityReachedError per requirements."
    }
  ],
  "architecture_constraints": [
    "API -> Service -> Repository dependency flow",
    "Business logic remains in Service"
  ],
  "security_considerations": [
    "User roles must be fetched from internal trusted service, never from client input."
  ],
  "verification_commands": [
    "pytest tests/product/"
  ],
  "assumptions": [
    "A mechanism to retrieve user role exists or can be integrated securely.",
    "Registration ID represents chronological insertion order."
  ],
  "open_questions": [
    "None, pending Tech Lead approval of the plan."
  ],
  "context_used": [
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "campusflow/domain.py",
    "campusflow/service.py",
    "campusflow/repository.py",
    "tests/product/test_service.py",
    "runs/CR-005/00-change-request.md",
    "runs/CR-005/02-human-requirement-decision.md",
    "runs/CR-001/03-implementation-plan.md"
  ]
}
```