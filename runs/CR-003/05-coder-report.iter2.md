The tasks requested in `CR-003` were already implemented in the codebase by previous iterations or were partially complete. The primary work was to address the linting error in `tests/product/test_cr003_extended.py` caused by an unused import and to verify the implementation meets the requirements.

### Tasks Completed
- **TASK-1, TASK-2, TASK-3, TASK-4**: All tasks were effectively pre-completed in the repository as verified by the passing tests and code inspection.
- **Cleanup**: Removed unused `DuplicateRegistrationError` import in `tests/product/test_cr003_extended.py` to fix the linting failure reported in the initial verification.

### Deviations from Plan
- None. The implementation of `DuplicateRegistrationError` in `campusflow/errors.py`, the `UNIQUE` constraint in `campusflow/repository.py`, the validation in `campusflow/service.py`, and the test update in `tests/product/test_known_gaps.py` were already present and satisfied the requirements.

### Notes for Verification
- `pytest tests/product/test_known_gaps.py` passed as expected.
- `pytest tests/product/test_service.py` passed, confirming no regressions.
- Linting (ruff) now passes without errors.

### Context Used
- `campusflow/errors.py`
- `campusflow/repository.py`
- `campusflow/service.py`
- `tests/product/test_known_gaps.py`
- `tests/product/test_cr003_extended.py`

```json
{
  "tasks_done": [
    {"id": "TASK-1", "files": ["campusflow/errors.py"]},
    {"id": "TASK-2", "files": ["campusflow/repository.py"]},
    {"id": "TASK-3", "files": ["campusflow/service.py"]},
    {"id": "TASK-4", "files": ["tests/product/test_known_gaps.py", "tests/product/test_cr003_extended.py"]}
  ],
  "deviations_from_plan": [],
  "notes_for_verification": ["All tests pass, no linting errors reported."],
  "context_used": [
    "campusflow/errors.py",
    "campusflow/repository.py",
    "campusflow/service.py",
    "tests/product/test_known_gaps.py",
    "tests/product/test_cr003_extended.py"
  ]
}
```