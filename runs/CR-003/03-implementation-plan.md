The implementation plan for `CR-003` to prevent duplicate registrations is as follows:

### Scope
- **In**: Implement registration uniqueness check in `CampusFlowService.register`, define `DuplicateRegistrationError`, and add a regression test.
- **Out**: Modifications to event creation, event deletion, or listing logic.

### Implementation Tasks
- `TASK-1`: Add `DuplicateRegistrationError` to `campusflow/errors.py`.
- `TASK-2`: Update `CampusFlowService.register` in `campusflow/service.py` to call `self.repository.has_registration(event_id, user_id)` and raise `DuplicateRegistrationError` if a registration already exists.
- `TASK-3`: Update `tests/product/test_service.py` with a regression test confirming that duplicate registration is rejected.

### Tests to Add or Change
- `test_registration_rejects_duplicate_registration(service)`: Verify `DuplicateRegistrationError` is raised when the same user registers twice for the same event.

### Existing Tests in Conflict
- None.

### Architecture Constraints
- Must maintain `Service -> Repository` direction. `CampusFlowService` will utilize the existing `SQLiteCampusFlowRepository.has_registration` method (which is already implemented but unused by Service).

### Security Considerations
- Ensure input sanitization (though `user_id` and `event_id` are passed through existing patterns).

### Verification Commands
- `pytest tests/product/test_service.py`

### Assumptions & Open Questions
- **Assumption**: Reusing the existing `SQLiteCampusFlowRepository.has_registration` method is sufficient and correct for the implementation.
- **Assumption**: Adding a specific `DuplicateRegistrationError` is acceptable given the need for distinct error handling per `SPEC.md`.

### Context Used
- `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`
- `campusflow/service.py`, `campusflow/repository.py`, `campusflow/errors.py`
- `tests/product/test_service.py`
- `change_requests/CR-003-duplicate-registration.md`

```json
{
  "scope": {
    "in": ["Implement DuplicateRegistrationError in errors.py", "Update register method in service.py to enforce uniqueness", "Add regression test in test_service.py"],
    "out": ["Modifications to other service methods", "Database schema changes"]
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
      "description": "Modify CampusFlowService.register to check for existing registration using repository.has_registration and raise DuplicateRegistrationError",
      "files": ["campusflow/service.py"],
      "covers": ["AC-CR003.2"]
    },
    {
      "id": "TASK-3",
      "description": "Add regression test in tests/product/test_service.py to verify duplicate registration is rejected",
      "files": ["tests/product/test_service.py"],
      "covers": ["AC-CR003.1", "AC-CR003.2", "AC-CR003.3", "AC-CR003.4"]
    }
  ],
  "tests_to_add_or_change": [
    {
      "test": "tests/product/test_service.py::test_registration_rejects_duplicate",
      "reason": "Verify that a user cannot register for the same event twice.",
      "covers": ["AC-CR003.2", "AC-CR003.4"]
    }
  ],
  "existing_tests_in_conflict": [],
  "architecture_constraints": ["Service must coordinate the business logic using Repository.", "API -> Service -> Repository dependency direction must be maintained."],
  "security_considerations": ["Ensure user input is handled according to existing standards in the repository layer."],
  "verification_commands": ["pytest tests/product/test_service.py"],
  "assumptions": ["The repository method `has_registration` is the correct and most efficient way to check for existing registrations."],
  "open_questions": [],
  "context_used": [
    "docs/REQUIREMENTS.md",
    "docs/SPEC.md",
    "docs/ARCHITECTURE.md",
    "campusflow/service.py",
    "campusflow/repository.py",
    "campusflow/errors.py",
    "tests/product/test_service.py",
    "runs/CR-003/00-change-request.md"
  ]
}
```