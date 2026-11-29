# Agentic Software Factory — CampusFlow

Proyecto final de **Ingeniería de Software asistida por IA** (UADY). Equipo de 3 personas.

> **La fábrica es el producto; CampusFlow es el escenario.**
> Flujo objetivo: Change Request → Intake → Planner → Human Gate → Coder → Test Analyst →
> Verification → Reviewer + Security → Human Review → Fix/Re-verify/Re-review → Evidence →
> Release Gate → **READY FOR HUMAN MERGE** (el merge siempre es humano).

## Dónde está cada cosa

| Necesito… | Ir a |
|---|---|
| Guion de la defensa (CR sorpresa en vivo, plan B) | [docs/factory/DEFENSE.md](docs/factory/DEFENSE.md) |
| Plan de 2 semanas, quién hace qué, checklist del jueves | [docs/factory/PLAN.md](docs/factory/PLAN.md) |
| Equipo, roles humanos y rotación por CR | [docs/factory/HUMAN_ROLES.md](docs/factory/HUMAN_ROLES.md) |
| Arquitectura y máquina de estados de la fábrica | [docs/factory/FACTORY_ARCHITECTURE.md](docs/factory/FACTORY_ARCHITECTURE.md), [docs/factory/STATE_MACHINE.md](docs/factory/STATE_MACHINE.md) |
| Contratos de los agentes | [factory_app/contracts/](factory_app/contracts/) |
| Decisiones de arquitectura (ADRs) | [docs/factory/decisions/](docs/factory/decisions/) |
| Formato de evidencia y `factory-run.json` | [runs/README.md](runs/README.md) |
| Requisitos del producto (fuente de verdad, no se editan para "cumplir") | [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md), [docs/SPEC.md](docs/SPEC.md) |

## Cómo correr la fábrica

**Opción 1: Factory Console (interfaz web local).**

```bash
uv sync
cp .env.example .env              # pon tu GOOGLE_API_KEY de AI Studio
uv run python scripts/console.py  # abre http://127.0.0.1:8765
```

1. Elige un Change Request en la barra lateral y presiona **Iniciar run**.
2. La fábrica corre hasta el siguiente Human Gate y se detiene. El formulario del gate solo deja
   firmar a los roles permitidos (nombre + rol + justificación). En Gate 2 se decide finding por finding.
3. Presiona **Continuar** para avanzar. Los artefactos (`runs/<CR>/`) y el historial se ven en la misma página.

La consola solo escucha en `127.0.0.1`, usa el mismo orquestador y las mismas validaciones de
gates que la CLI, y nunca hace merge.

Sin cuota de Gemini: `uv run python scripts/console.py --demo` corre el mismo flujo con agentes
**simulados** sobre una copia temporal (aviso "MODO DEMO" visible; no toca `runs/`).

**Opción 2: CLI.**

```bash
uv run python scripts/factory.py run CR-001
uv run python scripts/approve_gate.py CR-001 plan APPROVED "Plan revisado" --by "<nombre>" --role "Tech Lead"
uv run python scripts/factory.py resume CR-001
uv run python scripts/factory.py status CR-001   # muestra el siguiente paso
```

## Estado de la fábrica (milestones)

| Milestone | Qué cubre | Dónde |
|---|---|---|
| M1 Planeación | Intake + Planner, Gate 0 (aclaración) y Gate 1 (plan) bloqueantes | `factory_app/orchestrator.py`, `gates.py` |
| M2 Implementación | Coder con escritura limitada al plan, Test Analyst, Verification Gate (pytest + ruff + contratos) con loop y `BLOCKED` | `tools.py`, `scripts/verify_repo.py` |
| M3 Review + Security | Reviewer y Security en sesiones independientes y read-only; secret scan, SAST, Semgrep, pip-audit | `scripts/security_scan.py` |
| M4 Fix / release | Gate 2 por finding, Fix → Re-verify → Re-review, evidencia determinista, Gate 3 | `factory_app/evidence.py` |
| M5 Evaluación | E01–E06: normal, ambiguo, regresión, API inventada, seguridad, prompt injection | [evals/README.md](evals/README.md) |
| Operación | Factory Console, cuota de Gemini (sin reintentos inútiles, `retryDelay`), checkpoint/resume | `factory_app/console.py` |

Garantías que hace cumplir el código (no el modelo):

- Ningún agente avanza un Human Gate: solo una decisión firmada (nombre + rol permitido + razón).
- No hay transición a "merged"; el estado máximo es `READY_FOR_HUMAN_MERGE`, y requiere verificación `PASS`.
- El Coder solo escribe archivos del plan aprobado bajo `campusflow/` y `tests/`; el Reviewer nunca ve el razonamiento del Coder.
- Cada transición queda en `factory-state.json`; `factory-run.json` y `traceability.md` se generan de forma determinista.

## Verificación

```bash
uv run python scripts/verify_repo.py     # tests (producto + fábrica + evals deterministas), ruff, contratos
uv run python scripts/security_scan.py   # secretos, SAST, Semgrep, pip-audit
uv run python scripts/run_evals.py --cases E02,E06   # evals en vivo contra Gemini (consume cuota)
```

---

## Starter (documentación original)

Starter repository for the UADY course **Ingeniería de Software asistida por IA**.

This repository deliberately separates two systems:

1. **`campusflow/`** — the software product the factory must evolve.
2. **`factory_app/`** — an initial Google ADK skeleton for the software factory.

The goal is not to build the fanciest application. The goal is to engineer a repeatable **Human + AI Software Factory** that can transform a Change Request into verifiable software evidence.

## Reference stack

- Python 3.11+
- Google ADK
- Gemini Developer API via Google AI Studio
- Google Agents CLI
- Git + GitHub
- pytest + ruff
- Semgrep / dependency audit / secret scan (students add/configure)
- GitHub Actions

No Google Cloud billing is required for the starter.

## Setup

```bash
uvx google-agents-cli setup
uv sync
cp .env.example .env
```

Set the Google AI Studio key in `.env`:

```bash
GOOGLE_API_KEY="..."
```

Baseline:

```bash
uv run pytest -q
uv run ruff check campusflow tests factory_app scripts
```

## Run the ADK starter

```bash
uv run adk run factory_app
```

or:

```bash
uv run adk web --port 8000
```

The root ADK workflow currently executes only **Intake -> Planner**. This is intentional: the factory must stop for a human plan approval before implementation.

Run the starter eval dataset with:

```bash
agents-cli eval run
```

## Start a factory run

```bash
uv run python scripts/start_run.py CR-001
uv run python scripts/approve_gate.py CR-001 plan APPROVED "Plan reviewed by Tech Lead"
uv run python scripts/show_run.py CR-001
```

## Student mission

Extend the starter until the factory supports:

```text
Change Request
    |
Intake Agent
    |
Planner Agent
    |
HUMAN GATE: Product Owner / Tech Lead
    |
Coder Agent
    |
Deterministic Verification
    |
+-------------------+
|                   |
Reviewer Agent   Security Agent
|                   |
+---------+---------+
          |
HUMAN REVIEW
          |
Fix (if required)
          |
Re-verification
          |
Re-review
          |
HUMAN RELEASE GATE
          |
PR Evidence
```

### Mandatory principles

- Coder and Reviewer must not share the same review context.
- Reviewer and Security are read-only during first-pass review.
- Requirements are the source of truth.
- Never weaken tests to obtain PASS.
- LLM output is not verification.
- Deterministic checks belong in deterministic tools.
- Important transitions must produce evidence.
- Human decisions must be explicit and auditable.
- Never send secrets or real personal data to the Gemini Free Tier.

## Initial Change Requests

1. `CR-001-waitlist.md`
2. `CR-002-authorization.md`
3. `CR-003-duplicate-registration.md`
4. `CR-004-csv-export.md`
5. `CR-005-ambiguous-priority.md`

CR-005 is intentionally ambiguous. A good factory must stop for clarification rather than inventing policy.

## Intentionally incomplete

Students still have to implement:

- the complete orchestrator;
- bounded Coder write tools;
- Git branch/diff/commit evidence;
- security scanner integration;
- human finding decisions;
- fix -> reverify -> rereview;
- release readiness;
- traceability and `factory-run.json`;
- expanded agent evals.
