"""Factory Console: local web UI over the deterministic orchestrator.

The console never bypasses the factory: runs go through `FactoryOrchestrator`, and human
decisions go through `gates.record_gate_decision` (same role checks as the CLI). It binds
to 127.0.0.1 only and never returns secret values (only whether an API key is configured).

Start it with `uv run python scripts/console.py`.
"""

from __future__ import annotations

import os
import re
import threading
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import evidence
from .agents import GEMINI_MODEL
from .gates import FINDING_DECISIONS, GATE_SPECS, record_gate_decision
from .orchestrator import FactoryOrchestrator, HumanGateBlockedError, QuotaExhaustedError
from .state import (
    AWAITING_CLARIFICATION,
    AWAITING_FINDING_DECISIONS,
    AWAITING_PLAN_APPROVAL,
    AWAITING_RELEASE_DECISION,
    REPO_ROOT,
    TERMINAL_STATES,
    StateTransitionError,
    load_state,
    normalize_change_id,
    run_dir,
    state_path,
    utc_now,
)

STATIC_DIR = Path(__file__).parent / "console_static"
CR_ID_RE = re.compile(r"^CR-\d{3}$")
ARTIFACT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(md|txt|json)$")

# Which gate is waiting in each human-wait state.
GATE_BY_STATE = {
    AWAITING_CLARIFICATION: "clarification",
    AWAITING_PLAN_APPROVAL: "plan",
    AWAITING_FINDING_DECISIONS: "findings",
    AWAITING_RELEASE_DECISION: "release",
}
GATE_LABELS = {
    "clarification": "Human Gate 0 — Aclaración",
    "plan": "Human Gate 1 — Aprobación del plan",
    "findings": "Human Gate 2 — Decisión de findings",
    "release": "Human Gate 3 — Release",
}
TEAM = ["Ruben Perez", "Hector Castro", "Javier Ortiz"]

OrchestratorFactory = Callable[[Path, str | None], FactoryOrchestrator]
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")


class LaunchIn(BaseModel):
    model: str | None = None


class GateDecisionIn(BaseModel):
    decision: str
    reason: str
    by: str
    role: str
    finding_decisions: dict[str, str] = Field(default_factory=dict)


class JobRegistry:
    """One background orchestrator job per Change Request (LLM steps can take minutes)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._threads: dict[str, threading.Thread] = {}

    def get(self, cid: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(cid)
            return dict(job) if job else None

    def is_running(self, cid: str) -> bool:
        job = self.get(cid)
        return bool(job and job["status"] == "running")

    def start(self, cid: str, action: str, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            current = self._jobs.get(cid)
            if current and current["status"] == "running":
                raise HTTPException(409, f"{cid} already has a running job ({current['action']})")
            job = {
                "action": action,
                "status": "running",
                "started_at": utc_now(),
                "finished_at": None,
                "message": "",
            }
            self._jobs[cid] = job

        def _target() -> None:
            status, message = "done", ""
            try:
                state = fn()
                message = f"Run stopped at {state['status']}"
            except HumanGateBlockedError as exc:
                status, message = "blocked", str(exc)
            except QuotaExhaustedError as exc:
                status, message = "quota", _quota_message(exc)
            except Exception as exc:  # surfaced in the UI; full trace stays in the server log
                traceback.print_exc()
                status, message = "error", f"{type(exc).__name__}: {exc}"
            with self._lock:
                job.update(status=status, message=message, finished_at=utc_now())

        thread = threading.Thread(target=_target, name=f"factory-{cid}", daemon=True)
        self._threads[cid] = thread
        thread.start()
        return dict(job)

    def join(self, cid: str, timeout: float | None = None) -> None:
        thread = self._threads.get(cid)
        if thread:
            thread.join(timeout)


def _default_orchestrator(repo_root: Path, model: str | None = None) -> FactoryOrchestrator:
    return FactoryOrchestrator(repo_root=repo_root, model_override=model)


def _quota_message(exc: QuotaExhaustedError) -> str:
    wait = ""
    if exc.retry_after_seconds:
        hours, rem = divmod(int(exc.retry_after_seconds), 3600)
        wait = f" Google indica reintentar en ~{hours} h {rem // 60} min."
    return (
        f"Cuota de Gemini agotada para el modelo {exc.model or '?'}.{wait} "
        "El run quedó guardado en su estado actual: no se reintentó para no gastar más "
        "peticiones. Presiona Continuar cuando la cuota se reinicie, o usa otro modelo "
        "(campo 'Modelo') que tenga cuota propia."
    )


def _cr_title(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].split("—", 1)[-1].strip()
    return path.stem


def _validate_cid(change_id: str) -> str:
    cid = normalize_change_id(change_id)
    if not CR_ID_RE.match(cid):
        raise HTTPException(400, "Invalid Change Request id")
    return cid


def _gate_info(state: dict[str, Any]) -> dict[str, Any] | None:
    gate = GATE_BY_STATE.get(state["status"])
    if not gate:
        return None
    decided = state["human_gates"].get(gate) not in {None, "PENDING", "NOT_REQUIRED"}
    spec = GATE_SPECS[gate]
    info: dict[str, Any] = {
        "gate": gate,
        "label": GATE_LABELS[gate],
        "decided": decided,
        "current_decision": state["human_gates"].get(gate),
        "valid_decisions": sorted(spec["valid_decisions"]),
        "allowed_roles": sorted(spec["allowed_roles"]),
        "artifact": spec["artifact"],
    }
    if gate == "findings":
        decisions = evidence.effective_finding_decisions(state)
        info["findings"] = [
            {
                "id": f["id"],
                "source": f["source"],
                "severity": f.get("severity", ""),
                "file": f.get("file", ""),
                "evidence": f.get("evidence", ""),
                "recommendation": f.get("recommendation", ""),
                "decision": decisions.get(str(f["id"]).upper()),
            }
            for f in evidence.all_findings(state)
        ]
        info["finding_decisions"] = sorted(FINDING_DECISIONS)
    if gate == "release":
        info["evidence"] = state.get("evidence", {})
        info["verification"] = state.get("verification", {})
    return info


def create_app(
    repo_root: Path = REPO_ROOT,
    orchestrator_factory: OrchestratorFactory = _default_orchestrator,
    demo: bool = False,
) -> FastAPI:
    app = FastAPI(title="Agentic Software Factory — Console")
    jobs = JobRegistry()
    app.state.jobs = jobs

    def _run_summary(cid: str) -> dict[str, Any]:
        if not state_path(cid, repo_root).exists():
            return {"status": None}
        state = load_state(cid, repo_root)
        gate = _gate_info(state)
        return {
            "status": state["status"],
            "updated_at": state.get("updated_at"),
            "waiting_human": bool(gate and not gate["decided"]),
        }

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/config")
    def config() -> dict[str, Any]:
        return {
            "team": TEAM,
            "default_model": GEMINI_MODEL,
            "demo": demo,
            "api_key_configured": demo or bool(
                os.environ.get("GOOGLE_API_KEY")
                or os.environ.get("GEMINI_API_KEY")
                or _dotenv_has_key(repo_root)
            ),
            "gates": {k: GATE_LABELS[k] for k in GATE_SPECS},
        }

    @app.get("/api/change-requests")
    def change_requests() -> list[dict[str, Any]]:
        items = []
        for path in sorted((repo_root / "change_requests").glob("CR-*.md")):
            cid = path.name[:6]
            items.append(
                {
                    "id": cid,
                    "title": _cr_title(path),
                    "file": f"change_requests/{path.name}",
                    "job": jobs.get(cid),
                    **_run_summary(cid),
                }
            )
        return items

    @app.get("/api/change-requests/{change_id}")
    def change_request(change_id: str) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        matches = sorted((repo_root / "change_requests").glob(f"{cid}-*.md"))
        if not matches:
            raise HTTPException(404, f"{cid} not found")
        return {"id": cid, "content": matches[0].read_text(encoding="utf-8")}

    @app.get("/api/runs/{change_id}")
    def run_detail(change_id: str) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        job = jobs.get(cid)
        if not state_path(cid, repo_root).exists():
            return {"change_id": cid, "exists": False, "job": job}
        state = load_state(cid, repo_root)
        folder = run_dir(cid, repo_root)
        artifacts = sorted(p.name for p in folder.iterdir() if p.is_file())
        public_state = {
            k: state.get(k)
            for k in (
                "status",
                "branch",
                "created_at",
                "updated_at",
                "iterations",
                "human_gates",
                "verification",
                "rate_limit_retries",
                "model",
                "evidence",
            )
        }
        for key in ("review", "security"):
            public_state[key] = {
                k: v for k, v in state.get(key, {}).items() if k not in {"findings", "scanners"}
            }
        return {
            "change_id": cid,
            "exists": True,
            "state": public_state,
            "terminal": state["status"] in TERMINAL_STATES,
            "gate": _gate_info(state),
            "history": state.get("history", []),
            "artifacts": artifacts,
            "job": job,
        }

    @app.get("/api/runs/{change_id}/artifacts/{name}")
    def artifact(change_id: str, name: str) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        if not ARTIFACT_RE.match(name) or name == ".env":
            raise HTTPException(400, "Invalid artifact name")
        path = run_dir(cid, repo_root) / name
        if not path.is_file():
            raise HTTPException(404, "Artifact not found")
        return {"name": name, "content": path.read_text(encoding="utf-8", errors="replace")}

    def _launch(cid: str, action: str, body: LaunchIn | None) -> dict[str, Any]:
        model = (body.model or "").strip() if body else ""
        if model and not MODEL_RE.match(model):
            raise HTTPException(400, "Invalid model name")
        orch = orchestrator_factory(repo_root, model or None)
        fn = (lambda: orch.run(cid)) if action == "run" else (lambda: orch.resume(cid))
        return jobs.start(cid, action, fn)

    @app.post("/api/runs/{change_id}/start")
    def start(change_id: str, body: LaunchIn | None = None) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        if not sorted((repo_root / "change_requests").glob(f"{cid}-*.md")):
            raise HTTPException(404, f"{cid} not found")
        return _launch(cid, "run", body)

    @app.post("/api/runs/{change_id}/resume")
    def resume(change_id: str, body: LaunchIn | None = None) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        if not state_path(cid, repo_root).exists():
            raise HTTPException(404, f"Run {cid} has not been started")
        return _launch(cid, "resume", body)

    @app.post("/api/runs/{change_id}/gates/{gate}")
    def decide(change_id: str, gate: str, body: GateDecisionIn) -> dict[str, Any]:
        cid = _validate_cid(change_id)
        if jobs.is_running(cid):
            raise HTTPException(409, f"{cid} has a running job; wait for it to stop")
        try:
            state, path = record_gate_decision(
                cid,
                gate,
                body.decision,
                body.reason,
                by=body.by,
                role=body.role,
                finding_decisions=body.finding_decisions or None,
                repo_root=repo_root,
            )
        except (ValueError, StateTransitionError) as exc:
            raise HTTPException(400, str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"status": state["status"], "artifact": path.name}

    return app


def _dotenv_has_key(repo_root: Path) -> bool:
    env = repo_root / ".env"
    if not env.exists():
        return False
    for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
        key, _, value = line.partition("=")
        if key.strip() in {"GOOGLE_API_KEY", "GEMINI_API_KEY"} and value.strip().strip('"\''):
            return True
    return False
