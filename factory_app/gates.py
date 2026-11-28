"""Human Gate decision recording and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .evidence import ledger_entries_for_round
from .state import (
    AWAITING_CLARIFICATION,
    AWAITING_FINDING_DECISIONS,
    AWAITING_PLAN_APPROVAL,
    AWAITING_RELEASE_DECISION,
    NOT_READY,
    READY_FOR_HUMAN_MERGE,
    REJECTED,
    REPO_ROOT,
    StateTransitionError,
    load_state,
    normalize_change_id,
    run_dir,
    save_state,
    transition,
    utc_now,
)

GATE_SPECS: dict[str, dict[str, Any]] = {
    "clarification": {
        "expected_state": AWAITING_CLARIFICATION,
        "artifact": "02-human-requirement-decision.md",
        "valid_decisions": {"APPROVED", "REJECTED"},
        "allowed_roles": {"Product Owner"},
    },
    "plan": {
        "expected_state": AWAITING_PLAN_APPROVAL,
        "artifact": "04-human-plan-approval.md",
        "valid_decisions": {"APPROVED", "MODIFIED", "REJECTED"},
        "allowed_roles": {"Product Owner", "Tech Lead", "Product Owner / Tech Lead"},
    },
    "findings": {
        "expected_state": AWAITING_FINDING_DECISIONS,
        "artifact": "10-human-review-decisions.md",
        "valid_decisions": {"APPROVED", "ACCEPTED", "REJECTED", "MODIFIED", "DEFERRED"},
        "allowed_roles": {"Human Reviewer"},
    },
    "release": {
        "expected_state": AWAITING_RELEASE_DECISION,
        "artifact": "15-release-decision.json",
        "valid_decisions": {"READY_FOR_HUMAN_MERGE", "NOT_READY", "APPROVED", "REJECTED"},
        "allowed_roles": {"Release Manager"},
    },
}


FINDING_DECISIONS = {"ACCEPTED", "REJECTED", "MODIFIED", "DEFERRED"}


def parse_finding_decisions(items: list[str] | None) -> dict[str, str]:
    """Parse CLI `ID=DECISION` pairs (e.g. `RF-1=ACCEPTED`) into a mapping."""
    parsed: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Invalid finding decision {item!r}; expected ID=DECISION")
        fid, dec = item.split("=", 1)
        parsed[fid.strip().upper()] = dec.strip().upper()
    return parsed


def known_finding_ids(state: dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    for key in ("review", "security"):
        for finding in state.get(key, {}).get("findings", []) or []:
            if isinstance(finding, dict) and finding.get("id"):
                ids.add(str(finding["id"]).upper())
    return ids


def gate_artifact_name(gate_key: str, state: dict[str, Any]) -> str:
    """Official artifact name; Gate 2 rounds after the first get an `.iterN` suffix."""
    name = GATE_SPECS[gate_key]["artifact"]
    review_round = int(state.get("iterations", {}).get("review", 0))
    if gate_key == "findings" and review_round > 1:
        stem, ext = name.rsplit(".", 1)
        return f"{stem}.iter{review_round}.{ext}"
    return name


def _format_markdown_decision(record: dict[str, Any]) -> str:
    per_finding = ""
    if record.get("finding_decisions"):
        rows = "\n".join(
            f"| {fid} | `{dec}` |" for fid, dec in sorted(record["finding_decisions"].items())
        )
        per_finding = (
            "## Per-finding decisions\n\n| Finding | Decision |\n|---|---|\n" + rows + "\n\n"
        )
    return (
        f"# Human Gate Decision — {record['gate'].title()} ({record['change_id']})\n\n"
        f"- **Decision:** `{record['decision']}`\n"
        f"- **By:** {record['by']}\n"
        f"- **Role:** {record['role']}\n"
        f"- **Recorded at:** {record['recorded_at']}\n"
        f"- **Reason / Notes:** {record['reason']}\n\n"
        + per_finding
        + "```json\n"
        f"{json.dumps(record, indent=2)}\n"
        "```\n"
    )


def record_gate_decision(
    change_id: str,
    gate: str,
    decision: str,
    reason: str,
    *,
    by: str,
    role: str,
    finding_decisions: dict[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, Any], Path]:
    """Validate and record a signed human decision for a blocking Human Gate.

    For Gate 2 (`findings`), `finding_decisions` maps finding IDs (RF-n / SEC-n) to
    ACCEPTED / REJECTED / MODIFIED / DEFERRED. Findings not listed inherit the overall
    decision.
    """
    cid = normalize_change_id(change_id)
    gate_key = gate.strip().lower()
    dec = decision.strip().upper()
    clean_reason = reason.strip()
    clean_by = by.strip()
    clean_role = role.strip()

    if gate_key not in GATE_SPECS:
        raise ValueError(f"Invalid gate {gate!r}. Expected one of: {sorted(GATE_SPECS)}")
    spec = GATE_SPECS[gate_key]

    if dec not in spec["valid_decisions"]:
        raise ValueError(
            f"Invalid decision {decision!r} for gate {gate_key!r}. "
            f"Expected one of: {sorted(spec['valid_decisions'])}"
        )
    if not clean_reason:
        raise ValueError("Human decision requires a non-empty reason")
    if not clean_by:
        raise ValueError("Human decision requires --by (person name)")
    if not clean_role:
        raise ValueError("Human decision requires --role (human role)")

    # Enforce who may decide each gate (docs/factory/HUMAN_ROLES.md). Case-insensitive,
    # but the recorded role is normalized to the canonical spelling.
    canonical_roles = {r.lower(): r for r in spec["allowed_roles"]}
    if clean_role.lower() not in canonical_roles:
        raise ValueError(
            f"Role {clean_role!r} is not allowed to decide gate {gate_key!r}. "
            f"Allowed roles: {sorted(spec['allowed_roles'])}"
        )
    clean_role = canonical_roles[clean_role.lower()]

    # Normalize release aliases so state matches STATE_MACHINE.md
    if gate_key == "release":
        if dec == "APPROVED":
            dec = READY_FOR_HUMAN_MERGE
        elif dec == "REJECTED":
            dec = NOT_READY

    state = load_state(cid, repo_root)
    if state["status"] != spec["expected_state"]:
        raise StateTransitionError(
            f"Gate {gate_key!r} cannot be decided while run is in state "
            f"{state['status']!r} (expected {spec['expected_state']!r})"
        )
    # Check the release guard before writing any artifact, so a refused decision leaves
    # no signed record behind.
    if dec == READY_FOR_HUMAN_MERGE and state["verification"].get("status") != "PASS":
        raise StateTransitionError(
            "Cannot record READY_FOR_HUMAN_MERGE: latest verification.status must be PASS"
        )

    per_finding = {
        k.strip().upper(): v.strip().upper() for k, v in (finding_decisions or {}).items()
    }
    if per_finding and gate_key != "findings":
        raise ValueError("Per-finding decisions are only valid for the 'findings' gate")
    bad = {fid: d for fid, d in per_finding.items() if d not in FINDING_DECISIONS}
    if bad:
        raise ValueError(
            f"Invalid per-finding decisions {bad}. Expected one of: {sorted(FINDING_DECISIONS)}"
        )
    known = known_finding_ids(state)
    unknown = sorted(set(per_finding) - known) if known else []
    if unknown:
        raise ValueError(f"Unknown finding IDs {unknown}. Known findings: {sorted(known)}")

    record: dict[str, Any] = {
        "change_id": cid,
        "gate": gate_key,
        "decision": dec,
        "by": clean_by,
        "role": clean_role,
        "reason": clean_reason,
        "recorded_at": utc_now(),
    }
    if gate_key == "findings":
        record["review_round"] = int(state.get("iterations", {}).get("review", 0))
        record["finding_decisions"] = per_finding

    artifact_name = gate_artifact_name(gate_key, state)
    artifact_path = run_dir(cid, repo_root) / artifact_name
    if artifact_name.endswith(".json"):
        artifact_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    else:
        artifact_path.write_text(_format_markdown_decision(record), encoding="utf-8")

    actor = f"{clean_by} ({clean_role})"
    state["human_gates"][gate_key] = dec
    state.setdefault("human_decisions", []).append({**record, "artifact": artifact_name})
    if gate_key == "findings":
        state["finding_decisions"] = per_finding
        # Freeze this round's findings + decisions so later re-reviews cannot erase them.
        state.setdefault("finding_ledger", []).extend(ledger_entries_for_round(state))

    if gate_key in {"clarification", "plan"} and dec == "REJECTED":
        transition(
            state,
            REJECTED,
            actor=actor,
            artifact=artifact_name,
            note=clean_reason,
            repo_root=repo_root,
        )
    elif gate_key == "release":
        target = READY_FOR_HUMAN_MERGE if dec == READY_FOR_HUMAN_MERGE else NOT_READY
        transition(
            state,
            target,
            actor=actor,
            artifact=artifact_name,
            note=clean_reason,
            repo_root=repo_root,
        )
        # Final structured history now that the run reached a terminal state.
        from .evidence import write_factory_run

        write_factory_run(state, repo_root)
    else:
        state["history"].append(
            {
                "at": record["recorded_at"],
                "actor": actor,
                "session_id": None,
                "from": state["status"],
                "to": state["status"],
                "artifact": artifact_name,
                "note": f"Gate {gate_key} recorded as {dec}: {clean_reason}",
            }
        )
        save_state(state, repo_root)

    return state, artifact_path
