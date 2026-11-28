"""M4: Gate 2 routing, Fix -> Re-verify -> Re-review loop, evidence and Gate 3 (0 LLM calls)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from factory_app.gates import record_gate_decision
from factory_app.orchestrator import FactoryOrchestrator, HumanGateBlockedError
from factory_app.state import (
    AWAITING_FINDING_DECISIONS,
    AWAITING_RELEASE_DECISION,
    BLOCKED,
    NOT_READY,
    READY_FOR_HUMAN_MERGE,
    StateTransitionError,
    load_state,
)
from tests.factory.test_orchestrator import (
    _clean_security_runner,
    _intake_md,
    _make_fake_verifier,
    _make_workspace,
    _planner_md,
    _review_md,
    _security_md,
)

FIX_MARKER = "SECRET_FIX_REPORT_MARKER"


def _evidence_md(recommendation: str = "READY") -> str:
    payload = {
        "traceability": [
            {
                "requirement": "AC-CR001.2",
                "task": "TASK-1",
                "code": ["campusflow/service.py"],
                "tests": ["tests/product/test_waitlist.py"],
                "finding": "RF-1",
                "decision": "ACCEPTED",
            }
        ],
        "remaining_risks": [],
        "recommendation": recommendation,
        "context_used": ["runs/CR-001/07-verification.txt"],
    }
    return f"# Evidence Summary\n\n```json\n{json.dumps(payload, indent=2)}\n```\n"


def _make_runner(review_must_fix: list[int], sec_high: int = 0, seen: dict | None = None):
    """Fake agent runner; Reviewer returns review_must_fix[i] MUST_FIX findings on round i."""
    rounds = {"review": 0}
    seen = seen if seen is not None else {}

    def fake_runner(agent, prompt_text, session_id, initial_state):
        seen.setdefault(agent.name, []).append(prompt_text)
        if agent.name == "IntakeAgent":
            return _intake_md("PROCEED")
        if agent.name == "PlannerAgent":
            return _planner_md()
        if agent.name == "CoderAgent":
            return f"# Coder report\n{FIX_MARKER if 'FIX MODE' in prompt_text else ''}\n"
        if agent.name == "ReviewerAgent":
            n = review_must_fix[min(rounds["review"], len(review_must_fix) - 1)]
            rounds["review"] += 1
            return _review_md(must_fix=n)
        if agent.name == "SecurityAgent":
            return _security_md(high=sec_high if rounds["review"] == 1 else 0)
        if agent.name == "EvidenceAgent":
            return _evidence_md()
        return f"# {agent.name} report\n"

    return fake_runner


def _to_gate2(ws: Path, runner, verifier=None, **kwargs) -> FactoryOrchestrator:
    orch = FactoryOrchestrator(
        repo_root=ws,
        agent_runner=runner,
        verification_runner=verifier or _make_fake_verifier([True]),
        security_runner=_clean_security_runner,
        **kwargs,
    )
    orch.run("CR-001")
    record_gate_decision(
        "CR-001", "plan", "APPROVED", "Scope ok", by="Ruben Perez", role="Tech Lead",
        repo_root=ws,
    )
    state = orch.resume("CR-001")
    assert state["status"] == AWAITING_FINDING_DECISIONS
    return orch


def _decide_findings(ws: Path, decision: str, per_finding: dict | None = None):
    return record_gate_decision(
        "CR-001", "findings", decision, "Reviewed each finding",
        by="Hector Castro", role="Human Reviewer", finding_decisions=per_finding,
        repo_root=ws,
    )


def test_m4_no_fix_path_reaches_release_gate_and_blocks(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    orch = _to_gate2(ws, _make_runner([0]))

    # Gate 2 still blocks resume without a human decision.
    with pytest.raises(HumanGateBlockedError, match="Human Gate 2"):
        orch.resume("CR-001")

    _decide_findings(ws, "APPROVED")
    state = orch.resume("CR-001")
    assert state["status"] == AWAITING_RELEASE_DECISION
    assert state["iterations"]["fix"] == 0

    folder = ws / "runs" / "CR-001"
    for name in ("14-evidence-summary.md", "traceability.md", "factory-run.json"):
        assert (folder / name).exists(), name
    assert "AC-CR001.2" in (folder / "traceability.md").read_text(encoding="utf-8")
    assert state["evidence"]["recommendation"] == "READY"

    # Gate 3 blocks until the Release Manager decides.
    with pytest.raises(HumanGateBlockedError, match="Human Gate 3"):
        orch.resume("CR-001")
    with pytest.raises(ValueError, match="not allowed"):
        record_gate_decision(
            "CR-001", "release", "READY_FOR_HUMAN_MERGE", "ok", by="X", role="Tech Lead",
            repo_root=ws,
        )

    state, _ = record_gate_decision(
        "CR-001", "release", "READY_FOR_HUMAN_MERGE", "Evidence complete",
        by="Javier Ortiz", role="Release Manager", repo_root=ws,
    )
    assert state["status"] == READY_FOR_HUMAN_MERGE
    run = json.loads((folder / "factory-run.json").read_text(encoding="utf-8"))
    assert run["final_status"] == READY_FOR_HUMAN_MERGE
    assert [d["gate"] for d in run["human_decisions"]] == ["plan", "findings", "release"]
    assert run["metrics"]["human_interventions"] == 3
    assert (folder / "15-release-decision.json").exists()


def test_m4_fix_loop_only_authorized_findings_then_rereview(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    seen: dict = {}
    orch = _to_gate2(ws, _make_runner([2, 0], sec_high=1, seen=seen))

    with pytest.raises(ValueError, match="Unknown finding IDs"):
        _decide_findings(ws, "MODIFIED", {"RF-9": "ACCEPTED"})
    with pytest.raises(ValueError, match="Invalid per-finding"):
        _decide_findings(ws, "MODIFIED", {"RF-1": "MAYBE"})

    _decide_findings(
        ws, "MODIFIED", {"RF-1": "ACCEPTED", "RF-2": "REJECTED", "SEC-1": "DEFERRED"}
    )
    state = orch.resume("CR-001")

    # Fix -> Re-verify -> Re-review, then a fresh Gate 2 round.
    assert state["status"] == AWAITING_FINDING_DECISIONS
    assert state["human_gates"]["findings"] == "PENDING"
    assert state["iterations"] == {"verify": 2, "review": 2, "fix": 1}
    folder = ws / "runs" / "CR-001"
    for name in ("11-fix-report.md", "12-re-verification.txt", "13-re-review.md"):
        assert (folder / name).exists(), name
    assert not (folder / "07-verification.iter2.txt").exists()

    fix_prompt = seen["CoderAgent"][-1]
    assert "FIX MODE" in fix_prompt
    authorized = fix_prompt.split("### Authorized findings")[1].split("```", 2)[1]
    assert '"RF-1"' in authorized
    assert '"RF-2"' not in authorized and '"SEC-1"' not in authorized

    # Re-review stays independent: fresh session, no fix/coder report content.
    rereview_prompt = seen["ReviewerAgent"][-1]
    assert FIX_MARKER not in rereview_prompt
    assert "11-fix-report" not in rereview_prompt
    assert "10-human-review-decisions.md" in rereview_prompt

    _decide_findings(ws, "APPROVED")
    assert (folder / "10-human-review-decisions.iter2.md").exists()
    state = orch.resume("CR-001")
    assert state["status"] == AWAITING_RELEASE_DECISION
    run = json.loads((folder / "factory-run.json").read_text(encoding="utf-8"))
    assert run["metrics"]["coder_review_iterations"] == 1
    assert [v["phase"] for v in run["verification"]] == ["build", "fix-1"]

    # Round-1 decisions survive the clean re-review (DEFERRED stays visible as risk).
    ledger = {(f["round"], f["id"]): f["human_decision"] for f in run["findings"]}
    assert ledger == {(1, "RF-1"): "ACCEPTED", (1, "RF-2"): "REJECTED", (1, "SEC-1"): "DEFERRED"}
    trace = (folder / "traceability.md").read_text(encoding="utf-8")
    assert "| 1 | SEC-1 | Security | HIGH | campusflow/service.py | DEFERRED |" in trace


def test_m4_deferred_findings_skip_fix_and_appear_in_traceability(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    orch = _to_gate2(ws, _make_runner([1]))

    _decide_findings(ws, "DEFERRED")
    state = orch.resume("CR-001")
    assert state["status"] == AWAITING_RELEASE_DECISION
    assert state["iterations"]["fix"] == 0
    trace = (ws / "runs" / "CR-001" / "traceability.md").read_text(encoding="utf-8")
    assert "| 1 | RF-1 | Reviewer | MUST_FIX | campusflow/service.py | DEFERRED |" in trace

    state, _ = record_gate_decision(
        "CR-001", "release", "NOT_READY", "MUST_FIX deferred", by="Javier Ortiz",
        role="Release Manager", repo_root=ws,
    )
    assert state["status"] == NOT_READY


def test_m4_reverification_failures_block_after_max_fix_iterations(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    orch = _to_gate2(
        ws, _make_runner([1]), verifier=_make_fake_verifier([True, False]),
        max_fix_iterations=2,
    )
    _decide_findings(ws, "ACCEPTED")
    state = orch.resume("CR-001")
    assert state["status"] == BLOCKED
    assert state["iterations"]["fix"] == 2
    assert "max_fix_iterations" in state["history"][-1]["note"]
    assert (ws / "runs" / "CR-001" / "12-re-verification.iter2.txt").exists()


def test_m4_missing_artifact_blocks_evidence(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    orch = _to_gate2(ws, _make_runner([0]))
    (ws / "runs" / "CR-001" / "06-test-analysis.md").unlink()
    _decide_findings(ws, "APPROVED")
    state = orch.resume("CR-001")
    assert state["status"] == BLOCKED
    assert "06-test-analysis.md" in state["history"][-1]["note"]
    assert not (ws / "runs" / "CR-001" / "14-evidence-summary.md").exists()


def test_m4_release_ready_refused_without_passing_verification(tmp_path: Path):
    ws = _make_workspace(tmp_path)
    orch = _to_gate2(ws, _make_runner([0]))
    _decide_findings(ws, "APPROVED")
    orch.resume("CR-001")

    state = load_state("CR-001", ws)
    state["verification"]["status"] = "FAIL"
    (ws / "runs" / "CR-001" / "factory-state.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    with pytest.raises(StateTransitionError, match="verification.status must be PASS"):
        record_gate_decision(
            "CR-001", "release", "READY_FOR_HUMAN_MERGE", "ok", by="Javier Ortiz",
            role="Release Manager", repo_root=ws,
        )
    assert not (ws / "runs" / "CR-001" / "15-release-decision.json").exists()
    assert load_state("CR-001", ws)["status"] == AWAITING_RELEASE_DECISION

    with pytest.raises(ValueError, match="only valid for the 'findings' gate"):
        record_gate_decision(
            "CR-001", "release", "NOT_READY", "x", by="Javier Ortiz", role="Release Manager",
            finding_decisions={"RF-1": "ACCEPTED"}, repo_root=ws,
        )
