"""Factory Console API: drives the real orchestrator + gates with fake agents (0 LLM calls)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from factory_app.console import create_app
from factory_app.orchestrator import FactoryOrchestrator
from tests.factory.test_m4_release import _make_runner
from tests.factory.test_orchestrator import (
    _clean_security_runner,
    _make_fake_verifier,
    _make_workspace,
)


def _client(tmp_path: Path, review_must_fix: list[int] | None = None):
    ws = _make_workspace(tmp_path)
    runner = _make_runner(review_must_fix or [1, 0])

    def factory(repo_root: Path, model: str | None = None) -> FactoryOrchestrator:
        return FactoryOrchestrator(
            repo_root=repo_root,
            agent_runner=runner,
            verification_runner=_make_fake_verifier([True]),
            security_runner=_clean_security_runner,
            model_override=model,
        )

    app = create_app(repo_root=ws, orchestrator_factory=factory)
    return TestClient(app), app, ws


def _step(client: TestClient, app, kind: str) -> dict:
    r = client.post(f"/api/runs/CR-001/{kind}")
    assert r.status_code == 200, r.text
    app.state.jobs.join("CR-001", timeout=10)
    return client.get("/api/runs/CR-001").json()


def _decide(client: TestClient, gate: str, decision: str, role: str, **extra):
    body = {"decision": decision, "reason": "Reviewed", "by": "Ruben Perez", "role": role, **extra}
    return client.post(f"/api/runs/CR-001/gates/{gate}", json=body)


def test_console_lists_crs_and_serves_ui(tmp_path: Path):
    client, _app, _ws = _client(tmp_path)
    crs = client.get("/api/change-requests").json()
    assert [c["id"] for c in crs][:2] == ["CR-001", "CR-002"]
    assert crs[0]["title"] == "Event Waitlist"
    assert crs[0]["status"] is None
    assert "Factory Console" in client.get("/").text
    config = client.get("/api/config").json()
    assert set(config) == {"team", "api_key_configured", "gates", "default_model", "demo"}
    assert config["demo"] is False


def test_console_full_flow_through_all_gates(tmp_path: Path):
    client, app, ws = _client(tmp_path)

    d = _step(client, app, "start")
    assert d["state"]["status"] == "AWAITING_PLAN_APPROVAL"
    assert d["gate"]["gate"] == "plan" and not d["gate"]["decided"]

    # Role enforcement comes from gates.py, surfaced as 400.
    r = _decide(client, "plan", "APPROVED", "Release Manager")
    assert r.status_code == 400 and "not allowed" in r.json()["detail"]
    assert _decide(client, "plan", "APPROVED", "Tech Lead").status_code == 200

    d = _step(client, app, "resume")
    assert d["state"]["status"] == "AWAITING_FINDING_DECISIONS"
    assert [f["id"] for f in d["gate"]["findings"]] == ["RF-1"]

    r = _decide(client, "findings", "MODIFIED", "Human Reviewer",
                finding_decisions={"RF-1": "ACCEPTED"})
    assert r.status_code == 200
    d = _step(client, app, "resume")
    assert d["state"]["status"] == "AWAITING_FINDING_DECISIONS"
    assert d["state"]["iterations"]["fix"] == 1
    assert "13-re-review.md" in d["artifacts"]

    assert _decide(client, "findings", "APPROVED", "Human Reviewer").status_code == 200
    d = _step(client, app, "resume")
    assert d["state"]["status"] == "AWAITING_RELEASE_DECISION"
    assert d["gate"]["evidence"]["recommendation"] == "READY"

    # Resuming at an undecided gate reports "blocked", not an error.
    d = _step(client, app, "resume")
    assert d["job"]["status"] == "blocked"

    assert _decide(client, "release", "READY_FOR_HUMAN_MERGE", "Release Manager").status_code == 200
    d = client.get("/api/runs/CR-001").json()
    assert d["state"]["status"] == "READY_FOR_HUMAN_MERGE"
    assert d["terminal"] is True

    art = client.get("/api/runs/CR-001/artifacts/factory-run.json").json()
    assert '"final_status": "READY_FOR_HUMAN_MERGE"' in art["content"]


def test_console_rejects_bad_ids_and_artifact_paths(tmp_path: Path):
    client, _app, _ws = _client(tmp_path)
    assert client.get("/api/runs/..%2F..").status_code in {400, 404}
    assert client.post("/api/runs/CR-999/start").status_code == 404
    assert client.post("/api/runs/CR-001/resume").status_code == 404
    assert client.get("/api/runs/CR-001/artifacts/..%2F..%2F.env").status_code in {400, 404}
    assert client.get("/api/runs/CR-001/artifacts/.env").status_code == 400
    assert client.get("/api/runs/NOPE").status_code == 400
