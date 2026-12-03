The objective is to prevent duplicate registrations for the same event by modifying `CampusFlowService` to perform a check and updating the `SQLiteCampusFlowRepository` to enforce a unique database constraint.

### Scope
- **In:** Update `CampusFlowService` to enforce registration uniqueness, update `SQLiteCampusFlowRepository` schema to enforce uniqueness in SQLite, and resolve existing regression test in `tests/product/test_known_gaps.py`.
- **Out:** Modifying existing non-registration business logic or database schemas unrelated to registrations.

### Implementation Tasks
- **TASK-1**: Define `DuplicateRegistrationError` in `campusflow/errors.py`.
- **TASK-2**: Update `SQLiteCampusFlowRepository` in `campusflow/repository.py` to add `UNIQUE(event_id, user_id)` to the `registrations` table schema.
- **TASK-3**: Update `CampusFlowService` in `campusflow/service.py` to check for existing registrations using `repository.has_registration()` and raise `DuplicateRegistrationError` if a duplicate is attempted.
- **TASK-4**: Refactor `tests/product/test_known_gaps.py` to remove `@pytest.mark.xfail` and update the test to verify `DuplicateRegistrationError` is raised on duplicate registration.

### Tests to Add or Change
- **Change**: `tests/product/test_known_gaps.py` -> `test_duplicate_registration_is_rejected` (Remove `xfail`, add exception assertion, assert registration count).

### Existing Tests in Conflict
- `tests/product/test_known_gaps.py`: The test is currently marked `@pytest.mark.xfail` because it exposes the bug. As per Tech Lead decision, this test must be updated to pass as an assertion of correct behavior (`DuplicateRegistrationError`).

### Architecture Constraints
- `NFR-01`: Dependency direction `Service -> Repository` maintained.
- `NFR-02`: Logic added to `Service` with `Repository` support.

### Security Considerations
- Ensure input sanitization continues to be respected. The change does not introduce new security vulnerabilities.

### Verification Commands
- `pytest tests/product/test_known_gaps.py`
- `pytest tests/product/test_service.py` (to ensure no regressions)

### Assumptions & Open Questions
- Assume `DuplicateRegistrationError` should follow the same pattern as existing exceptions.

### Context Used
- `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
- `campusflow/service.py`, `campusflow/repository.py`
- `tests/product/test_known_gaps.py`
- `runs/CR-003/04-human-plan-approval.md`

```json
{
  "scope": {
    "in": [
      "campusflow/errors.py",
      "campusflow/repository.py",
      "campusflow/service.py",
      "tests/product/test_known_gaps.py"
    ],
    "out": [
      "Other domains not related to registration"
    ]
  },
  "tasks": [
    {
      "id": "TASK-1",
      "description": "Define DuplicateRegistrationError in campusflow/errors.py",
      "files": ["campusflow/errors.py"],
      "covers": ["AC-CR003.2"]
    },
    {
      "id": "TASK-2",
      "description": "Add UNIQUE(event_id, user_id) constraint to registrations table in SQLiteCampusFlowRepository",
      "files": ["campusflow/repository.py"],
      "covers": ["AC-CR003.2"]
    },
    {
      "id": "TASK-3",
      "description": "Update CampusFlowService.register to check existing registration and raise DuplicateRegistrationError",
      "files": ["campusflow/service.py"],
      "covers": ["AC-CR003.2"]
    },
    {
      "id": "TASK-4",
      "description": "Update tests/product/test_known_gaps.py to assert duplicate registration is rejected",
      "files": ["tests/product/test_known_gaps.py"],
      "covers": ["AC-CR003.4"]
    }
  ],
  "tests_to_add_or_change": [
    {
      "test": "tests/product/test_known_gaps.py",
      "reason": "Fix bug and turn regression test into a passing test",
      "covers": ["AC-CR003.1", "AC-CR003.2", "AC-CR003.3", "AC-CR003.4"]
    }
  ],
  "existing_tests_in_conflict": [
    {
      "test": "tests/product/test_known_gaps.py",
      "proposal": "Remove @pytest.mark.xfail, add explicit assertion for DuplicateRegistrationError and check registration count is 1"
    }
  ],
  "architecture_constraints": [
    "Dependency direction: API -> Service -> Repository maintained",
    "Logic split between Service (validation) and Repository (DB constraints)"
  ],
  "security_considerations": [
    "No new secrets or exposure introduced"
  ],
  "verification_commands": [
    "pytest tests/product/test_known_gaps.py",
    "pytest tests/product/test_service.py"
  ],
  "assumptions": [
    "DuplicateRegistrationError is the appropriate error name"
  ],
  "open_questions": [],
  "context_used": [
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "campusflow/service.py",
    "campusflow/repository.py",
    "tests/product/test_known_gaps.py",
    "runs/CR-003/04-human-plan-approval.md"
  ]
}
```