# Architecture

## Product (`CampusFlow`)

```text
FastAPI adapter                  (campusflow/api.py)
      |
      v
CampusFlowService                (campusflow/service.py — business rules & authorization)
      |
      v
SQLiteCampusFlowRepository       (campusflow/repository.py — parameterized SQLite persistence)
      |
      v
SQLite                           (events, registrations)
```

### Layering Rules (`NFR-01`)
- **API (`campusflow/api.py`)**: HTTP transport, Pydantic schema validation (`EventCreate`, `EventUpdate`, `RegistrationCreate`), header extraction (`X-Actor-Id`, `X-Actor-Role`), and domain-error-to-HTTP mapping (`400`, `403`, `404`). Must not implement business policy.
- **Service (`campusflow/service.py`)**: Single source of truth for business rules and authorization:
  - Event creation/validation (`title`, `capacity > 0`, `owner_id`).
  - Event modification authorization (`CR-002`): requires non-empty `actor_id` and either `actor_role == "ADMIN"` or `actor_id == event.owner_id` (loaded from repository, never trusting client-supplied ownership); raises `AuthorizationError` with zero partial mutation.
  - Duplicate registration prevention (`CR-003`): rejects duplicate `(event_id, user_id)` with `DuplicateRegistrationError` (both `ACTIVE` and `WAITLISTED`).
  - Capacity & FIFO waitlist (`CR-001`): registers as `ACTIVE` while active count `< capacity`, otherwise `WAITLISTED`; cancelling an `ACTIVE` registration promotes the earliest `WAITLISTED` user in FIFO order.
- **Repository (`campusflow/repository.py`)**: Parameterized SQLite queries over `events` and `registrations` (with `status TEXT NOT NULL` and `UNIQUE(event_id, user_id)`). Must not decide business policy.
- **Domain & Errors (`campusflow/domain.py`, `campusflow/errors.py`)**: Immutable dataclasses (`Event`, `Registration`) and explicit domain exceptions (`InvalidEventError`, `EventNotFoundError`, `CapacityReachedError`, `RegistrationNotFoundError`, `DuplicateRegistrationError`, `AuthorizationError`).

### HTTP Endpoints (`campusflow/api.py`)
- `GET /events` — list events.
- `POST /events` (`201`) — create event.
- `PATCH /events/{event_id}` — update event (`X-Actor-Id`, `X-Actor-Role`; `403` on `AuthorizationError`, `404` on `EventNotFoundError`, `400` on `CampusFlowError`).
- `POST /events/{event_id}/registrations` (`201`) — register user (`ACTIVE` or `WAITLISTED`).
- `DELETE /events/{event_id}/registrations/{user_id}` (`204`) — cancel registration and promote FIFO waitlist if applicable.

---

## Factory (`Agentic Software Factory`)

```text
Change Request (change_requests/CR-XXX-*.md)
      |
      v
[Orchestrator — Python determinista: factory_app/orchestrator.py + state.py]
      |
      +--> IntakeAgent (RO) -----(ambiguo)-----> HUMAN GATE 0 (Product Owner aclara) --> IntakeAgent
      |         | PROCEED
      +--> PlannerAgent (RO) ------------------> HUMAN GATE 1 (PO + Tech Lead: APPROVED / MODIFIED / REJECTED)
      |         | APPROVED
      +--> CoderAgent (solo archivos del plan) -> TestAnalystAgent (solo tests/)
      |         |
      +--> Verification Gate determinista (scripts/verify_repo.py: pytest + ruff + contract_checks)
      |         |-- FAIL --> vuelve a CoderAgent (máx. 3 iteraciones -> BLOCKED)
      |         | PASS
      +--> ReviewerAgent (RO, sesión nueva) + SecurityAgent (RO + scanners, sesión nueva)
      |         |
      +--> HUMAN GATE 2 (Human Reviewer: ACCEPTED / REJECTED / MODIFIED / DEFERRED por finding)
      |         |-- findings autorizados --> CoderAgent (FIX) -> Re-verify -> Re-review -> HUMAN GATE 2
      |         | sin fixes pendientes
      +--> EvidenceAgent (14-evidence-summary.md, traceability.md, factory-run.json)
      |         |
      +--> HUMAN GATE 3 (Release Manager: READY_FOR_HUMAN_MERGE / NOT_READY)
      |
      v
READY_FOR_HUMAN_MERGE  (estado máximo automatizado; el merge a main siempre es humano)
```

### Key Factory Principles
- **Deterministic orchestration**: `factory_app/orchestrator.py` and `factory_app/state.py` control all state transitions, checkpoints (`runs/CR-XXX/factory-state.json`), rate-limit retries (`429`/`503`), and gate guards; the LLM never controls workflow routing or merges.
- **Least privilege & YAML contracts**: 7 Google ADK agents (`factory_app/agents.py`, `factory_app/prompts.py`, `factory_app/tools.py`) governed by explicit contracts in `factory_app/contracts/*.yaml` and validated by `factory_app/contract_checks.py`.
- **Independent review & security**: `ReviewerAgent` and `SecurityAgent` run in fresh isolated ADK sessions (`InMemorySessionService`), strictly read-only, grounded in `git diff`, requirements, architecture, tests, deterministic verification (`07-verification*.txt`), and security scanners (`scripts/security_scan.py`, plus `Semgrep` and `pip-audit` in GitHub Actions `.github/workflows/verify.yml`). The Reviewer never treats the Coder's own report or claims as proof.
- **Human-in-the-Loop & Interfaces**: 4 blocking gates signed with name, role, timestamp, and mandatory reason (`factory_app/gates.py`), operable via CLI (`scripts/factory.py`, `scripts/approve_gate.py`) or the local Factory Console (`scripts/console.py`, including `--demo` mode).
- **Evidence & Evaluations**: Auditable run artifacts in `runs/CR-XXX/` (`00`–`15`, `traceability.md`, `factory-run.json`) and factory guardrail/live evaluations `E01–E06` in `tests/eval/`, `scripts/run_evals.py`, and `evals/results/`.

For detailed design, state transitions, roles, and ADRs, see:
- [docs/factory/FACTORY_ARCHITECTURE.md](factory/FACTORY_ARCHITECTURE.md)
- [docs/factory/STATE_MACHINE.md](factory/STATE_MACHINE.md)
- [docs/factory/HUMAN_ROLES.md](factory/HUMAN_ROLES.md)
- [docs/factory/decisions/](factory/decisions/)
