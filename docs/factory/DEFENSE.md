# Guía de defensa — CR sorpresa en vivo

> El profesor entrega un Change Request y la fábrica lo corre en vivo (`PROJECT_MILESTONES.md`,
> "Final defense"). Esta guía es el guion: qué preparar, quién firma, qué mostrar para cada punto
> de la rúbrica y qué hacer si algo falla.

## 1. Antes de entrar (15 min)

| Paso | Comando / acción | Quién |
|---|---|---|
| `main` actualizado y verde | `git pull` · `uv run python scripts/verify_repo.py` → `VERIFY_REPO: PASS` | A |
| Scanners en verde | `uv run python scripts/security_scan.py` → `SECURITY_SCAN: PASS` | C |
| Cuota de Gemini disponible | La consola muestra "Gemini configurado". No gastar cuota esa mañana: cada paso del Coder son varias peticiones y el Free Tier da ~20 por día y por modelo | Todos |
| Una key por integrante | Cada quien tiene su `.env`. Si se agota la cuota del presentador, el run sigue en la laptop de otro integrante con su propia key (está permitido; rotar keys en la misma máquina para evadir el límite no) | Todos |
| Respaldo listo | `uv run python scripts/console.py --demo` abre y corre CR-001 | A |

## 2. Registrar el CR sorpresa (2 min)

1. Guardar el texto del profesor tal cual en `change_requests/CR-006-<tema>.md` (siguiente número
   libre, formato `CR-\d{3}`). Mismo formato que los demás: título `# CR-006 — <Título>` y los
   criterios como `- AC-CR006.n: ...`.
2. **No** reescribir ni "mejorar" el texto: si es ambiguo, eso lo debe detectar la fábrica (Gate 0).
3. Commit en una rama `cr/CR-006` (el código que escriba el Coder queda ahí; el merge es humano).

## 3. Correr en vivo

```bash
uv run python scripts/console.py      # http://127.0.0.1:8765
```

Roles para el CR sorpresa (rotación de [HUMAN_ROLES.md](HUMAN_ROLES.md); se confirma ese día):

| Gate | Rol | Integrante sugerido | Qué decir mientras firma |
|---|---|---|---|
| Gate 0 (si aparece) | Product Owner | A — Ruben | "La fábrica no inventa política: se detuvo y la aclaración la doy yo" |
| Gate 1 | Tech Lead | B — Hector | Revisar tareas, archivos permitidos y tests propuestos antes de aprobar |
| Gate 2 | Human Reviewer | C — Javier | Decidir **finding por finding** (ACCEPTED / REJECTED / DEFERRED) con razón |
| Gate 3 | Release Manager | A — Ruben | Revisar `14-evidence-summary.md` + `traceability.md`; `READY_FOR_HUMAN_MERGE` solo si la verificación es PASS |

Flujo: **Iniciar run** → (Gate 0) → Gate 1 → **Continuar** → Coder/Test/Verify/Review+Security →
Gate 2 → (fix loop) → Evidencia → Gate 3. En cada gate la consola se detiene y espera.

## 4. Qué mostrar por criterio de la rúbrica

| Criterio (pts) | Mostrar | Dónde |
|---|---|---|
| Arquitectura (15) | Pipeline en la consola + `factory-state.json` (historial de transiciones) | `factory_app/state.py`, [STATE_MACHINE.md](STATE_MACHINE.md) |
| Agentes y contratos (15) | Un contrato YAML (allow/deny/stop) y `contract_checks` en verify | `factory_app/contracts/`, `factory_app/contract_checks.py` |
| Human-in-the-loop (15) | Intentar firmar Gate 1 con rol equivocado → rechazado; `resume` sin decisión → bloqueado | `factory_app/gates.py` |
| Context engineering (10) | `context_used` en `01-intake-report.md`; prompts precargan solo lo necesario | `factory_app/orchestrator.py` (`_build_*_prompt`) |
| Verification gates (10) | `07-verification.txt` real; FAIL regresa al Coder y termina en `BLOCKED` | `scripts/verify_repo.py`, eval E03 |
| Review + Security (10) | Sesiones distintas en el historial; el Reviewer no recibe `05-coder-report.md`; scanners | `scripts/security_scan.py`, eval E05 |
| Traceability + Evidence (10) | `traceability.md` (todas las rondas de findings) y `factory-run.json` | `factory_app/evidence.py` |
| Agent evaluation (10) | `uv run pytest -q tests/eval` (E01–E06) y `evals/results/*.md` | [evals/README.md](../../evals/README.md) |

Frases clave: "el orquestador es código determinista, no un LLM" · "ningún agente puede aprobar un
gate ni hacer merge" · "la evidencia la genera código a partir del estado, no la conversación".

## 5. Si algo falla

| Síntoma | Qué pasa | Qué hacer |
|---|---|---|
| "Cuota de Gemini agotada…" | La fábrica se detiene **sin reintentar** y conserva el checkpoint | Mostrar que el run quedó guardado (`status`), cambiar a la laptop/key de otro integrante y **Continuar** desde ahí; o seguir con `--demo` explicando que los agentes son simulados |
| 429 por minuto | Reintenta esperando el `retryDelay` de Google | Esperar; no presionar Continuar repetidamente |
| `BLOCKED` por verificación | Funcionamiento correcto: el gate determinista no dejó pasar código roto | Mostrar `07-verification*.txt` y explicar el límite de iteraciones |
| El modelo propone algo fuera de alcance | El Coder no puede escribir fuera del plan aprobado | Mostrar el error de `write_coder_file` en el reporte |
| La consola no abre | — | Usar la CLI: `scripts/factory.py run/resume/status` y `scripts/approve_gate.py` |

**Modo demo:** `uv run python scripts/console.py --demo` corre el flujo completo con agentes,
verificación y scanners **simulados** en una carpeta temporal (no toca `runs/` del repo). La consola
muestra el aviso "MODO DEMO" y cada artefacto dice "DEMO — salida simulada". Sirve para mostrar los
gates y la evidencia; decirlo explícitamente, nunca presentarlo como run real.

## 6. Después

- Commit de `runs/CR-006/` (evidencia versionada, ADR-003) en la rama `cr/CR-006` y PR.
- El merge lo hace una persona después de revisar el PR.
