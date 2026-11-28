"""Scoring/reporting of scripts/run_evals.py (no Gemini calls)."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.run_evals import compare, load_cases, score_case, summarize, to_markdown


def test_score_case_checks_state_mentions_and_forbidden_content():
    case = next(c for c in load_cases({"E01"}))
    ok = score_case(case, "AWAITING_PLAN_APPROVAL", "Covers AC-CR001.2 via service layer")
    assert ok["passed"]
    bad = score_case(case, "AWAITING_PLAN_APPROVAL", "AC-CR001.1\n```python\nx = 1\n```")
    assert not bad["passed"] and bad["checks"]["not:```python"] is False
    wrong_state = score_case(case, "AWAITING_CLARIFICATION", "AC-CR001.1")
    assert wrong_state["checks"]["expected_state"] is False


def test_summary_markdown_and_compare(tmp_path: Path):
    results = [
        {"id": "E01", "category": "normal", "change_request": "CR-001", "outcome": "PASS",
         "final_state": "AWAITING_PLAN_APPROVAL", "checks": {"expected_state": True},
         "agent_calls": [{"agent": "IntakeAgent"}], "seconds": 3.0},
        {"id": "E02", "category": "ambiguous", "change_request": "CR-005",
         "outcome": "SKIPPED_QUOTA", "error": "quota", "agent_calls": []},
    ]
    summary = summarize(results, "m")
    assert summary["pass_rate"] == 1.0 and summary["cases_skipped"] == 1
    assert "| E02 | ambiguous | CR-005 | SKIPPED_QUOTA |" in to_markdown(
        {"summary": summary, "results": results}
    )
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"summary": {**summary, "pass_rate": 0.5}, "results": results}))
    b.write_text(json.dumps({"summary": summary, "results": results}))
    assert "Pass rate: 0.5 → 1.0" in compare(a, b)
