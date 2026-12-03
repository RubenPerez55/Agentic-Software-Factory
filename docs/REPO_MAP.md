# Repository Map

## Producto (CampusFlow)

| Path | Purpose |
|---|---|
| `campusflow/domain.py` | Product entities |
| `campusflow/repository.py` | SQLite persistence |
| `campusflow/service.py` | Business rules |
| `campusflow/api.py` | HTTP adapter |

## Fábrica (`factory_app/`)

| Path | Purpose |
|---|---|
| `factory_app/agent.py` | ADK root agent |
| `factory_app/agents.py` | Specialized agents |
| `factory_app/tools.py` | Bounded tools (read/search with allowlist, scoped write for Coder/Test Analyst, read-only git diff, verification and security scanners, run evidence) |
| `factory_app/prompts.py` | Agent contracts (prompt form) |
| `factory_app/contracts/` | Agent contracts (YAML: context, allow/deny, output, stop conditions) |
| `factory_app/contract_checks.py` | Deterministic agent-contract checks (used by Verification Gate) |
| `factory_app/state.py` | Explicit state machine and checkpoint persistence (`factory-state.json`) |
| `factory_app/gates.py` | Blocking Human Gate validation and signed decision artifacts |
| `factory_app/orchestrator.py` | Deterministic Python orchestrator running isolated ADK sessions |
| `factory_app/evidence.py` | Deterministic evidence consolidation: required artifacts, effective finding decisions, `traceability.md` fallback and `factory-run.json` |
| `factory_app/console.py` | Factory Console: local web UI (127.0.0.1) over the same orchestrator and gates |
| `factory_app/console_static/` | Static page served by the console |
| `factory_app/demo.py` | Demo mode: simulated agents on a temporary copy (no Gemini, real repo untouched) |
| `factory_app/workflows.py` | ADK workflow (planning phase) |

## Scripts (`scripts/`)

| Path | Purpose |
|---|---|
| `scripts/factory.py` | CLI: `run`, `resume`, `status` for a Change Request |
| `scripts/approve_gate.py` | Record a signed Human Gate decision (name, role, reason) |
| `scripts/console.py` | Start the Factory Console (`--demo` for simulated agents) |
| `scripts/verify_repo.py` | Verification Gate: pytest + ruff + agent contracts (`--change CR-XXX` saves `07-verification.txt`) |
| `scripts/security_scan.py` | Security Gate scanners: secrets, built-in SAST, Semgrep and pip-audit (when installed) |
| `scripts/run_evals.py` | Live evals against Gemini (E01-E06), results and `--compare` |
| `scripts/start_run.py`, `scripts/show_run.py` | Initialize a run folder / print a run's state |

## Entradas, evidencia y evaluación

| Path | Purpose |
|---|---|
| `change_requests/` | Work input (CR-001 to CR-005) |
| `runs/` | Generated evidence per CR (versioned); format in `runs/README.md` |
| `evals/` | Eval documentation (`README.md`) and live results (`evals/results/`, incl. `compare-before-after.md`) |
| `tests/product/` | CampusFlow tests (baseline, waitlist, authorization, duplicates) |
| `tests/factory/` | Factory tests: contracts, tools, orchestrator, console, demo, quota, security scan, release |
| `tests/eval/` | Eval datasets and deterministic guardrail tests (no Gemini calls) |

## Documentación

| Path | Purpose |
|---|---|
| `docs/REQUIREMENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md` | Product source of truth (not edited to make code pass) |
| `docs/factory/` | Factory design: architecture, state machine, human roles, plan, defense guide (`DEFENSE.md`), ADRs (team documentation, not product requirements) |
