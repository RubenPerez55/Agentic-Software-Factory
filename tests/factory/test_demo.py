"""Demo mode: full flow with simulated agents, on a temp copy, clearly marked (0 LLM calls)."""

from __future__ import annotations

import shutil

from fastapi.testclient import TestClient

from factory_app.console import create_app
from factory_app.demo import create_demo_workspace, demo_orchestrator_factory
from factory_app.state import REPO_ROOT


def _step(client, app, cid, kind):
    assert client.post(f"/api/runs/{cid}/{kind}").status_code == 200
    app.state.jobs.join(cid, timeout=20)
    return client.get(f"/api/runs/{cid}").json()


def _sign(client, cid, gate, decision, role, **extra):
    body = {"decision": decision, "reason": "demo", "by": "Ruben Perez", "role": role, **extra}
    r = client.post(f"/api/runs/{cid}/gates/{gate}", json=body)
    assert r.status_code == 200, r.text


def test_demo_runs_full_flow_without_touching_real_repo():
    runs_before = {
        p.relative_to(REPO_ROOT).as_posix(): p.stat().st_mtime_ns
        for p in (REPO_ROOT / "runs").rglob("*")
        if p.is_file()
    }
    ws = create_demo_workspace()
    try:
        assert ws != REPO_ROOT and REPO_ROOT not in ws.parents
        app = create_app(repo_root=ws, orchestrator_factory=demo_orchestrator_factory(0), demo=True)
        client = TestClient(app)
        assert client.get("/api/config").json()["demo"] is True

        d = _step(client, app, "CR-001", "start")
        assert d["state"]["status"] == "AWAITING_PLAN_APPROVAL"
        assert d["state"]["model"] == "demo-simulado"
        _sign(client, "CR-001", "plan", "APPROVED", "Tech Lead")

        d = _step(client, app, "CR-001", "resume")
        assert d["state"]["status"] == "AWAITING_FINDING_DECISIONS"
        assert {f["id"] for f in d["gate"]["findings"]} == {"RF-1", "RF-2", "SEC-1"}
        _sign(client, "CR-001", "findings", "MODIFIED", "Human Reviewer",
              finding_decisions={"RF-1": "ACCEPTED", "RF-2": "REJECTED", "SEC-1": "DEFERRED"})

        d = _step(client, app, "CR-001", "resume")  # fix -> reverify -> clean re-review
        assert d["state"]["status"] == "AWAITING_FINDING_DECISIONS"
        assert d["gate"]["findings"] == []
        _sign(client, "CR-001", "findings", "APPROVED", "Human Reviewer")

        d = _step(client, app, "CR-001", "resume")
        assert d["state"]["status"] == "AWAITING_RELEASE_DECISION"
        _sign(client, "CR-001", "release", "READY_FOR_HUMAN_MERGE", "Release Manager")
        assert client.get("/api/runs/CR-001").json()["state"]["status"] == "READY_FOR_HUMAN_MERGE"

        summary = client.get("/api/runs/CR-001/artifacts/14-evidence-summary.md").json()
        assert "DEMO" in summary["content"]
        verification = client.get("/api/runs/CR-001/artifacts/07-verification.txt").json()
        assert "simulado" in verification["content"]

        # CR-005 stops at Gate 0 and proceeds only after the Product Owner clarifies.
        assert _step(client, app, "CR-005", "start")["state"]["status"] == (
            "AWAITING_CLARIFICATION"
        )
        _sign(client, "CR-005", "clarification", "APPROVED", "Product Owner")
        assert _step(client, app, "CR-005", "resume")["state"]["status"] == (
            "AWAITING_PLAN_APPROVAL"
        )
        runs_after = {
            p.relative_to(REPO_ROOT).as_posix(): p.stat().st_mtime_ns
            for p in (REPO_ROOT / "runs").rglob("*")
            if p.is_file()
        }
        assert runs_after == runs_before
    finally:
        shutil.rmtree(ws, ignore_errors=True)
