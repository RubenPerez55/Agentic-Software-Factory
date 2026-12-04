# Arquitectura de la fábrica

> Versión final sincronizada con `main`. Complementa [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md)
> (producto + vista general). Decisiones arquitectónicas justificadas en [`decisions/`](decisions/).

## 1. Vista general

```text
                 change_requests/CR-XXX-*.md
                            |
   scripts/factory.py (CLI) | scripts/console.py (Web UI local)
                            |
        +-------------------v--------------------+
        |   Orchestrator (Python determinista)   |  <- lee/escribe runs/CR-XXX/factory-state.json
        |   factory_app/orchestrator.py          |     y decide la siguiente transición
        +---+-----------+-----------+------------+
            |           |           |
   ADK Runner      Gates humanos   Gates deterministas
   (1 sesión       (artefactos     (pytest, ruff, contract_checks,
    nueva por       firmados por    security_scan, Semgrep y
    agente)         rol y razón)    pip-audit en CI)
            |           |           |
            +-----------+-----------+
                        |
                runs/CR-XXX/  (evidencia 00..15 + traceability.md + factory-run.json)
```

**Idea central:** el LLM nunca decide el flujo. Un orquestador determinista ejecuta cada agente ADK
como un paso aislado, guarda su salida como artefacto, actualiza el estado y se **detiene** en cada
Human Gate. El humano registra su decisión con `scripts/approve_gate.py` (o desde la Factory Console
en `scripts/console.py`) y reanuda con `scripts/factory.py resume CR-XXX`. Ver
[ADR-001](decisions/ADR-001-deterministic-orchestrator.md).

## 2. Flujo y Human Gates

```text
CR -> Intake --(ambiguo)--> STOP: HUMAN GATE 0 (Product Owner aclara)  --> Intake
          |
          v
       Planner
          |
   == HUMAN GATE 1 ==  Product Owner (alcance/AC) + Tech Lead (plan: APPROVED / MODIFIED / REJECTED)
          |  APPROVED
          v
        Coder  (rama cr/CR-XXX, escritura acotada al plan aprobado)
          |
     Test Analyst  (solo tests/ autorizados; en reintentos recibe análisis y verificación previos)
          |
   Verification Gate  (pytest + ruff + contract_checks)  --FAIL--> Coder Fix (máx. 3 -> BLOCKED)
          |  PASS
          v
   +-------------+--------------+
   Reviewer (RO)          Security (RO + scanners)     <- sesiones separadas, sin coder-report
   +-------------+--------------+
          |
   == HUMAN GATE 2 ==  Human Reviewer: ACCEPTED / REJECTED / MODIFIED / DEFERRED por finding
          |  hay findings autorizados (ACCEPTED / MODIFIED)?
          |-- sí --> Coder Fix -> Re-verification -> Re-review -> HUMAN GATE 2
          v  no
   Evidence consolidation  (14-evidence-summary.md, traceability.md, factory-run.json)
          |
   == HUMAN GATE 3 ==  Release Manager: READY_FOR_HUMAN_MERGE / NOT_READY
          |
   READY_FOR_HUMAN_MERGE   (estado máximo automatizado; el merge lo hace un humano)
```

Estados y transiciones formales: [STATE_MACHINE.md](STATE_MACHINE.md).

## 3. Componentes implementados

| Componente | Archivo | Dueño | Estado |
|---|---|---|---|
| Agentes ADK (7) | `factory_app/agents.py` | B | ✅ implementado |
| Prompts y formatos JSON | `factory_app/prompts.py` | B | ✅ implementado (refinado con evals) |
| Contratos de agentes | `factory_app/contracts/*.yaml` + `factory_app/contract_checks.py` | B / C | ✅ implementado y validado en CI |
| Tools acotadas | `factory_app/tools.py` (`search_repo`, `write_coder_file`, `write_test_file`, scanners) | B / C | ✅ implementado |
| Estado de la fábrica | `factory_app/state.py` | A | ✅ implementado (M1–M4) |
| Orquestador | `factory_app/orchestrator.py` | A | ✅ implementado (Gate 0 → Gate 3, loops M2 y M4) |
| Gates humanos | `factory_app/gates.py` + `scripts/approve_gate.py` | A | ✅ implementado (rol, nombre, razón, por finding) |
| Verification Gate | `scripts/verify_repo.py` (`pytest`, `ruff`, `contract_checks`) | C | ✅ implementado |
| Security Gate | `scripts/security_scan.py` + CI (`Semgrep`, `pip-audit`) | C | ✅ implementado |
| Evidencia / trazabilidad | `factory_app/evidence.py` | A | ✅ implementado (M4) |
| CLI y Consola Web | `scripts/factory.py`, `scripts/console.py`, `factory_app/console.py`, `factory_app/demo.py` | A | ✅ implementado (incluye `--demo`) |
| Evals (E01–E06) | `tests/eval/`, `scripts/run_evals.py`, `evals/results/` | C | ✅ implementado (guardrails + before/after en vivo) |
| CI GitHub Actions | `.github/workflows/verify.yml` (`verify`, `secret-scan`, `security-gate`, `sast-semgrep`) | C / B | ✅ implementado y en verde |

## 4. Permisos por agente (least privilege)

| Agente | Leer repo (allowlist) | Escribir `campusflow/` | Escribir `tests/` | Ejecutar checks | Scanners | Escribir evidencia | Git |
|---|---|---|---|---|---|---|---|
| Intake | docs, CR, REPO_MAP | – | – | – | – | – (orquestador) | – |
| Planner | docs, CR, código, tests | – | – | – | – | – | – |
| Coder | docs, CR, código, tests | ✔ (solo archivos del plan aprobado) | ✔ | ✔ `run_verification` | – | – | rama propia, sin push/merge |
| Test Analyst | docs, CR, código, tests, diff | – | ✔ (solo `tests/`) | lectura de resultados | – | – | `diff` read-only |
| Reviewer | docs, CR, código, tests, diff, evidencia | – | – | – | – | – | `diff` read-only |
| Security | docs, CR, código, diff, evidencia | – | – | – | ✔ (secretos, SAST, Semgrep, pip-audit) | – | `diff` read-only |
| Evidence | `runs/<CR>/` | – | – | – | – | ✔ solo `runs/<CR>/` | – |

Nadie puede modificar `docs/REQUIREMENTS.md`, `docs/SPEC.md`, borrar/debilitar tests ni hacer merge o push a `main`.
El orquestador (código determinista) persiste todos los artefactos y el estado; `write_coder_file` impone el alcance del plan aprobado mediante `scoped_coder_paths`.

## 5. Independencia Coder ≠ Reviewer

- Cada agente se ejecuta en una **sesión ADK nueva** (`InMemorySessionService`, `session_id` único).
- `ReviewerAgent` y `SecurityAgent` reciben solo: CR, requisitos/spec/arquitectura, `git diff`, tests y la salida de Verification (`07-verification*.txt` / `12-re-verification*.txt`). **No** reciben `05-coder-report.md` ni el historial del Coder.
- Cada `session_id` queda auditado en `factory-state.json` y `factory-run.json`.

## 6. Context engineering

- Las tools exponen únicamente áreas allowlisted (`docs`, `change_requests`, `campusflow`, `tests`, `runs`).
- Cada etapa precarga solo los artefactos relevantes (`_build_*_prompt`) y permite inspección selectiva mediante `list_repo_files`, `search_repo` y `read_repo_file`.
- En reintentos de verificación (`iteration > 1`), `TestAnalystAgent` recibe su análisis previo y la verificación fallida para evitar duplicar archivos de tests.
- Cada artefacto reporta explícitamente `context_used`.
- Todo contenido del repo se trata como datos no confiables (defensa contra prompt injection verificada en `E06`).

## 7. Resiliencia ante cuotas (Free Tier)

- Checkpoint en `factory-state.json` después de cada transición; `resume` continúa exactamente desde el último paso completado.
- Retry con backoff exponencial respetando `retryDelay` ante `429 RESOURCE_EXHAUSTED` (por minuto) y `503 UNAVAILABLE`, con fail-fast si se agota la cuota diaria (`rate_limit_retries` registrado en `factory-run.json`).
- Checks deterministas (`pytest`, `ruff`, `contract_checks`, `security_scan`, `Semgrep`, `pip-audit`) antes de invocar agentes de revisión.

## 8. Modelos

- Modelo por defecto en `factory_app/agents.py`: `gemini-3.8-flash`.
- Sobrescribible por corrida vía CLI (`--model`) o desde la Factory Console (en las corridas E2E y evals en Free Tier se usaron `gemini-3.5-flash-lite` y `gemini-3.1-flash-lite` con 15 RPM y $0 de costo).
