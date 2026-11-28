"""Deterministic evidence consolidation (no LLM): required artifacts, findings, factory-run.json.

The Evidence Agent writes the narrative summary (`14-evidence-summary.md`); everything that
must be reproducible — artifact completeness, effective finding decisions, traceability
fallback and `factory-run.json` — is computed here from `factory-state.json` and the run
folder, never from the model conversation.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .state import REPO_ROOT, run_dir, utc_now

# Artifacts that must exist before CONSOLIDATING_EVIDENCE can produce a release package.
REQUIRED_ARTIFACTS = (
    "00-change-request.md",
    "01-intake-report.md",
    "03-implementation-plan.md",
    "04-human-plan-approval.md",
    "05-coder-report.md",
    "06-test-analysis.md",
    "07-verification.txt",
    "08-review-report.md",
    "09-security-report.md",
    "10-human-review-decisions.md",
)

FIX_DECISIONS = {"ACCEPTED", "MODIFIED"}


def missing_required_artifacts(state: dict[str, Any], repo_root: Path = REPO_ROOT) -> list[str]:
    """Required artifacts absent from runs/<CR>/ (fix-loop artifacts only if a fix ran)."""
    folder = run_dir(state["change_id"], repo_root)
    required = list(REQUIRED_ARTIFACTS)
    if int(_iterations(state).get("fix", 0)) > 0:
        required += ["11-fix-report.md", "12-re-verification.txt", "13-re-review.md"]
    return [name for name in required if not (folder / name).exists()]


def _iterations(state: dict[str, Any]) -> dict[str, Any]:
    return state.get("iterations", {}) or {}


def all_findings(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Latest Reviewer + Security findings recorded in state, tagged with their source."""
    findings: list[dict[str, Any]] = []
    for key, source in (("review", "Reviewer"), ("security", "Security")):
        for finding in state.get(key, {}).get("findings", []) or []:
            if isinstance(finding, dict) and finding.get("id"):
                findings.append({**finding, "source": source})
    return findings


def effective_finding_decisions(state: dict[str, Any]) -> dict[str, str]:
    """Per-finding human decision, falling back to the overall Gate 2 decision."""
    overall = str(state.get("human_gates", {}).get("findings", "PENDING")).upper()
    explicit = {k.upper(): v.upper() for k, v in (state.get("finding_decisions") or {}).items()}
    return {
        str(f["id"]).upper(): explicit.get(str(f["id"]).upper(), overall)
        for f in all_findings(state)
    }


def findings_require_fix(state: dict[str, Any]) -> bool:
    """True when Human Gate 2 authorized at least one finding to be fixed."""
    overall = str(state.get("human_gates", {}).get("findings", "PENDING")).upper()
    explicit = {v.upper() for v in (state.get("finding_decisions") or {}).values()}
    if explicit & FIX_DECISIONS:
        return True
    # Overall ACCEPTED/MODIFIED applies to every finding not listed explicitly.
    listed = {k.upper() for k in (state.get("finding_decisions") or {})}
    unlisted = [f for f in all_findings(state) if str(f["id"]).upper() not in listed]
    return overall in FIX_DECISIONS and bool(unlisted)


def authorized_findings(state: dict[str, Any]) -> list[dict[str, Any]]:
    decisions = effective_finding_decisions(state)
    return [
        {**f, "human_decision": decisions.get(str(f["id"]).upper())}
        for f in all_findings(state)
        if decisions.get(str(f["id"]).upper()) in FIX_DECISIONS
    ]


def ledger_entries_for_round(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Current round's findings with their effective decision (recorded at Gate 2)."""
    decisions = effective_finding_decisions(state)
    review_round = int(_iterations(state).get("review", 0))
    return [
        {
            "round": review_round,
            "id": f["id"],
            "source": f["source"],
            "severity": f.get("severity"),
            "file": f.get("file"),
            "human_decision": decisions.get(str(f["id"]).upper(), "PENDING"),
        }
        for f in all_findings(state)
    ]


def finding_ledger(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Every finding from every review round with its decision (newest round last).

    Earlier rounds are frozen in `state['finding_ledger']` when Gate 2 is decided, so a
    re-review never erases DEFERRED / REJECTED findings from the evidence.
    """
    ledger = list(state.get("finding_ledger", []))
    current_round = int(_iterations(state).get("review", 0))
    if not any(entry.get("round") == current_round for entry in ledger):
        ledger += ledger_entries_for_round(state)
    return ledger


def render_traceability(state: dict[str, Any], rows: list[dict[str, Any]] | None) -> str:
    """Render traceability.md from Evidence Agent rows, or a deterministic fallback."""
    cid = state["change_id"]
    lines = [
        f"# Traceability — {cid}",
        "",
        "Requirement → Task → Code → Test → Finding → Human decision.",
        "",
    ]
    if rows:
        lines += [
            "| Requirement / AC | Task | Code | Test | Finding | Human decision |",
            "|---|---|---|---|---|---|",
        ]
        for row in rows:
            if not isinstance(row, dict):
                continue
            cells = [
                row.get("requirement", ""),
                row.get("task", ""),
                ", ".join(row.get("code", []) or []) if isinstance(row.get("code"), list)
                else row.get("code", ""),
                ", ".join(row.get("tests", []) or []) if isinstance(row.get("tests"), list)
                else row.get("tests", ""),
                row.get("finding", "") or "—",
                row.get("decision", "") or "—",
            ]
            lines.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    else:
        lines.append(
            "> Evidence Agent did not provide traceability rows; deterministic fallback "
            "built from recorded findings and Human Gate 2 decisions."
        )
    lines += ["", "## Findings and human decisions (all review rounds)", ""]
    ledger = finding_ledger(state)
    if ledger:
        lines += [
            "| Round | Finding | Source | Severity | File | Human decision |",
            "|---|---|---|---|---|---|",
        ]
        for f in ledger:
            lines.append(
                f"| {f.get('round', '')} | {f['id']} | {f['source']} | {f.get('severity', '')} | "
                f"{f.get('file', '')} | {f.get('human_decision', 'PENDING')} |"
            )
    else:
        lines.append("No findings were reported in any review round.")
    return "\n".join(lines) + "\n"


def git_output(args: list[str], repo_root: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else None


def build_factory_run(state: dict[str, Any], repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Structured, reproducible run history built only from state + artifacts."""
    history = state.get("history", [])
    steps = []
    for seq, event in enumerate(history, start=1):
        steps.append(
            {
                "seq": seq,
                "state": event.get("to"),
                "from": event.get("from"),
                "actor": event.get("actor"),
                "session_id": event.get("session_id"),
                "at": event.get("at"),
                "artifact": event.get("artifact"),
                "note": event.get("note"),
            }
        )

    fix_iterations = int(_iterations(state).get("fix", 0))
    findings = finding_ledger(state)

    return {
        "change_id": state["change_id"],
        "final_status": state["status"],
        "branch": state.get("branch"),
        "base_commit": state.get("base_commit"),
        "head_commit": git_output(["rev-parse", "HEAD"], repo_root),
        "started_at": state.get("created_at"),
        "finished_at": utc_now(),
        "model": state.get("model"),
        "human_gates": state.get("human_gates", {}),
        "steps": steps,
        "human_decisions": state.get("human_decisions", []),
        "verification": state.get("verification_log", [state.get("verification", {})]),
        "review": {k: v for k, v in state.get("review", {}).items() if k != "findings"},
        "security": {k: v for k, v in state.get("security", {}).items() if k != "findings"},
        "findings": findings,
        "metrics": {
            "verify_iterations": int(_iterations(state).get("verify", 0)),
            "review_rounds": int(_iterations(state).get("review", 0)),
            "coder_review_iterations": fix_iterations,
            "human_interventions": len(state.get("human_decisions", [])),
            "rate_limit_retries": int(state.get("rate_limit_retries", 0)),
        },
    }


def write_factory_run(state: dict[str, Any], repo_root: Path = REPO_ROOT) -> Path:
    path = run_dir(state["change_id"], repo_root) / "factory-run.json"
    path.write_text(json.dumps(build_factory_run(state, repo_root), indent=2) + "\n",
                    encoding="utf-8")
    return path
