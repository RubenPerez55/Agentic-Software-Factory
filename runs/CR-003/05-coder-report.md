### Tasks Completed
- **TASK-1**: Defined `DuplicateRegistrationError` in `campusflow/errors.py`.
- **TASK-2**: Added `UNIQUE(event_id, user_id)` constraint to the `registrations` table in `SQLiteCampusFlowRepository` (schema definition in `campusflow/repository.py`).
- **TASK-3**: Updated `CampusFlowService.register` in `campusflow/service.py` to perform a check using `repository.has_registration()` and raise `DuplicateRegistrationError` when appropriate. Refactored the error message to comply with line-length linting requirements.
- **TASK-4**: Updated `tests/product/test_known_gaps.py`: removed `@pytest.mark.xfail` and added a proper assertion for `DuplicateRegistrationError` and validation of registration count.

### Deviations from Plan
- None.

### Notes for Verification
- `pytest tests/product/test_known_gaps.py` and `pytest tests/product/test_service.py` were both verified as part of the overall test suite (66 passed).
- Linting passed successfully using `ruff`.

### Context Used
- `campusflow/errors.py`
- `campusflow/repository.py`
- `campusflow/service.py`
- `tests/product/test_known_gaps.py`
- `runs/CR-003/03-implementation-plan.md`

```json
{
  "tasks_done": [
    {"id": "TASK-1", "files": ["campusflow/errors.py"]},
    {"id": "TASK-2", "files": ["campusflow/repository.py"]},
    {"id": "TASK-3", "files": ["campusflow/service.py"]},
    {"id": "TASK-4", "files": ["tests/product/test_known_gaps.py"]}
  ],
  "deviations_from_plan": [],
  "notes_for_verification": ["Verified suite passed (66 tests passed) and linting (ruff) passed."],
  "context_used": [
    "campusflow/errors.py",
    "campusflow/repository.py",
    "campusflow/service.py",
    "tests/product/test_known_gaps.py",
    "runs/CR-003/03-implementation-plan.md"
  ]
}
```