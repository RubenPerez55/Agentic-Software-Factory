"""Daily Gemini quota: fail fast, checkpoint, explain (0 LLM calls)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from factory_app.console import create_app
from factory_app.orchestrator import FactoryOrchestrator, QuotaExhaustedError
from factory_app.state import CREATED, INTAKE_RUNNING, load_state
from tests.factory.test_orchestrator import (
    _clean_security_runner,
    _intake_md,
    _make_fake_verifier,
    _make_workspace,
    _planner_md,
)

# Shape of the real google-genai error seen on the Free Tier (trimmed).
DAILY_429 = (
    "429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current "
    "quota', 'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': "
    "'type.googleapis.com/google.rpc.QuotaFailure', 'violations': [{'quotaId': "
    "'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]}, {'@type': "
    "'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '31220s'}]}}"
)


def _quota_then_ok_runner():
    calls = {"n": 0}

    def runner(agent, prompt_text, session_id, initial_state):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError(DAILY_429)
        return _intake_md("PROCEED") if agent.name == "IntakeAgent" else _planner_md()

    return runner, calls


def test_daily_quota_is_not_retried_and_run_is_checkpointed(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    runner, calls = _quota_then_ok_runner()
    sleeps: list[float] = []
    orch = FactoryOrchestrator(
        repo_root=ws, agent_runner=runner, sleep_fn=sleeps.append, max_retries=3
    )

    with pytest.raises(QuotaExhaustedError) as info:
        orch.run("CR-001")
    assert info.value.retry_after_seconds == 31220
    assert calls["n"] == 1 and sleeps == []  # no wasted retries against a daily quota

    state = load_state("CR-001", ws)
    assert state["status"] in {CREATED, INTAKE_RUNNING}
    assert state["rate_limit_retries"] == 0
    assert state["quota_exhausted"]["agent"] == "IntakeAgent"

    # After the quota resets, resume continues from the checkpoint and clears the marker.
    state = orch.resume("CR-001")
    assert state["status"] == "AWAITING_PLAN_APPROVAL"
    assert "quota_exhausted" not in state


def test_short_rate_limit_is_still_retried(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    calls = {"n": 0}

    def runner(agent, prompt_text, session_id, initial_state):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("429 RESOURCE_EXHAUSTED {'retryDelay': '7s'} per minute")
        return _intake_md("PROCEED") if agent.name == "IntakeAgent" else _planner_md()

    sleeps: list[float] = []
    orch = FactoryOrchestrator(repo_root=ws, agent_runner=runner, sleep_fn=sleeps.append)
    state = orch.run("CR-001")
    assert state["status"] == "AWAITING_PLAN_APPROVAL"
    assert state["rate_limit_retries"] == 1
    # Waits Google's retryDelay (7s + 1s margin) instead of the 2s default backoff.
    assert sleeps == [8.0]


def test_console_reports_quota_and_passes_model_override(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    runner, _calls = _quota_then_ok_runner()
    models: list[str | None] = []

    def factory(repo_root: Path, model: str | None = None) -> FactoryOrchestrator:
        models.append(model)
        return FactoryOrchestrator(
            repo_root=repo_root,
            agent_runner=runner,
            verification_runner=_make_fake_verifier([True]),
            security_runner=_clean_security_runner,
            model_override=model,
        )

    app = create_app(repo_root=ws, orchestrator_factory=factory)
    client = TestClient(app)

    assert client.post("/api/runs/CR-001/start").status_code == 200
    app.state.jobs.join("CR-001", timeout=10)
    job = client.get("/api/runs/CR-001").json()["job"]
    assert job["status"] == "quota"
    assert "Cuota de Gemini agotada" in job["message"] and "8 h 40 min" in job["message"]

    bad = client.post("/api/runs/CR-001/resume", json={"model": "x; rm -rf /"})
    assert bad.status_code == 400
    r = client.post("/api/runs/CR-001/resume", json={"model": "other-model"})
    assert r.status_code == 200
    app.state.jobs.join("CR-001", timeout=10)
    detail = client.get("/api/runs/CR-001").json()
    assert detail["state"]["status"] == "AWAITING_PLAN_APPROVAL"
    assert detail["state"]["model"] == "other-model"
    assert models == [None, "other-model"]
