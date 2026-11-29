"""Demo mode: simulated agents over a throwaway workspace (backup for the live defense).

Nothing here talks to Gemini or touches the real repository. The orchestrator, state
machine, Human Gates and evidence code are the real ones; only the agent outputs, the
verification run and the scanners are simulated, and every simulated artifact says so.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from .orchestrator import FactoryOrchestrator
from .state import REPO_ROOT, run_dir, utc_now

DEMO_BANNER = "> **DEMO — salida simulada, no generada por Gemini.**\n\n"
AMBIGUOUS_CRS = {"CR-005"}


def create_demo_workspace(repo_root: Path = REPO_ROOT) -> Path:
    """Copy docs + change requests into a temp folder; runs are written only there."""
    ws = Path(tempfile.mkdtemp(prefix="asf-demo-"))
    for folder in ("docs", "change_requests"):
        shutil.copytree(repo_root / folder, ws / folder)
    (ws / "runs").mkdir()
    return ws


def _acs(repo_root: Path, cid: str) -> list[str]:
    matches = sorted((repo_root / "change_requests").glob(f"{cid}-*.md"))
    text = matches[0].read_text(encoding="utf-8") if matches else ""
    return re.findall(r"AC-CR\d{3}\.\d+", text) or [f"AC-{cid}"]


def _md(title: str, body: str, payload: dict[str, Any]) -> str:
    return f"# {title}\n\n{DEMO_BANNER}{body}\n\n```json\n{json.dumps(payload, indent=2)}\n```\n"


class DemoAgents:
    """Scripted agent outputs: review round 1 finds issues, the re-review is clean."""

    def __init__(self, repo_root: Path, delay_seconds: float = 1.2) -> None:
        self.repo_root = repo_root
        self.delay_seconds = delay_seconds
        self.review_rounds: dict[str, int] = {}

    def __call__(self, agent, prompt_text, session_id, initial_state) -> str:
        time.sleep(self.delay_seconds)
        cid = session_id.split("-")[0] + "-" + session_id.split("-")[1]
        acs = _acs(self.repo_root, cid)
        name = agent.name
        if name == "IntakeAgent":
            ambiguous = cid in AMBIGUOUS_CRS and "02-human-requirement-decision.md" not in (
                prompt_text
            )
            return _md(
                "Intake Report",
                "Ambigüedad: el CR no define la política." if ambiguous
                else f"Criterios identificados: {', '.join(acs)}.",
                {
                    "requested_outcome": f"Implement {cid}",
                    "affected_requirements": ["FR-03"],
                    "acceptance_criteria": acs,
                    "likely_areas": ["campusflow/service.py", "campusflow/repository.py"],
                    "ambiguities": ["Policy not defined in requirements"] if ambiguous else [],
                    "conflicts": [],
                    "context_used": ["docs/REPO_MAP.md", "docs/REQUIREMENTS.md"],
                    "recommendation": "HUMAN_CLARIFICATION_REQUIRED" if ambiguous else "PROCEED",
                },
            )
        if name == "PlannerAgent":
            return _md(
                "Implementation Plan",
                "Plan en capas API → Service → Repository.",
                {
                    "scope": {"in": [cid], "out": ["Unrelated refactors"]},
                    "tasks": [
                        {"id": "TASK-1", "description": "Service rule",
                         "files": ["campusflow/service.py"], "covers": acs},
                        {"id": "TASK-2", "description": "Tests", "files": ["tests/product/"
                         "test_service.py"], "covers": acs},
                    ],
                    "tests_to_add_or_change": acs,
                    "existing_tests_in_conflict": [],
                    "architecture_constraints": ["API -> Service -> Repository"],
                    "security_considerations": [],
                    "verification_commands": ["uv run python scripts/verify_repo.py"],
                    "assumptions": [],
                    "open_questions": [],
                    "context_used": ["docs/ARCHITECTURE.md"],
                },
            )
        if name == "CoderAgent":
            fix = "FIX MODE" in prompt_text
            return _md(
                "Fix Report" if fix else "Coder Report",
                "Solo findings autorizados." if fix else "Implementación del plan aprobado.",
                {"tasks_done": [{"id": "TASK-1", "files": ["campusflow/service.py"]}],
                 "deviations_from_plan": [], "notes_for_verification": [],
                 "context_used": ["runs/" + cid + "/03-implementation-plan.md"]},
            )
        if name == "TestAnalystAgent":
            return _md("Test Analysis", "Cobertura por criterio.", {"coverage": acs})
        if name == "ReviewerAgent":
            round_no = self.review_rounds.get(cid, 0) + 1
            self.review_rounds[cid] = round_no
            findings = [] if round_no > 1 else [{
                "id": "RF-1", "severity": "MUST_FIX", "ac": acs[:1],
                "file": "campusflow/service.py", "line": 30,
                "evidence": "Edge case without test", "recommendation": "Add regression test",
            }, {
                "id": "RF-2", "severity": "OPTIONAL", "ac": [], "file": "campusflow/api.py",
                "line": 12, "evidence": "Naming", "recommendation": "Rename variable",
            }]
            return _md("Review Report", f"Ronda {round_no}.",
                       {"findings": findings, "apis_verified": ["CampusFlowService"],
                        "context_used": ["docs/SPEC.md"]})
        if name == "SecurityAgent":
            round_no = self.review_rounds.get(cid, 1)
            findings = [] if round_no > 1 else [{
                "id": "SEC-1", "severity": "MEDIUM", "category": "authz",
                "file": "campusflow/service.py", "evidence": "Owner not re-checked",
                "recommendation": "Compare stored owner",
            }]
            return _md("Security Report", "Basado en scanners simulados.",
                       {"scanner_results": [], "findings": findings,
                        "context_used": ["docs/REQUIREMENTS.md"]})
        if name == "EvidenceAgent":
            return _md(
                "Evidence Summary",
                "Resumen consolidado de artefactos del run (demo).",
                {"traceability": [
                    {"requirement": ac, "task": "TASK-1", "code": ["campusflow/service.py"],
                     "tests": ["tests/product/test_service.py"], "finding": "", "decision": ""}
                    for ac in acs
                ], "remaining_risks": [], "recommendation": "READY", "context_used": []},
            )
        return f"# {name}\n\n{DEMO_BANNER}"


def demo_verifier(change_id: str, repo_root: Path, iteration: int) -> tuple[bool, str, str]:
    name = "07-verification.txt" if iteration == 1 else f"07-verification.iter{iteration}.txt"
    text = (
        f"# Verification {change_id} (iteration {iteration}) — {utc_now()}\n"
        "DEMO — resultado simulado; no se ejecutó pytest.\nVERIFY_REPO: PASS\n"
    )
    (run_dir(change_id, repo_root) / name).write_text(text, encoding="utf-8")
    return True, text, name


def demo_security(_repo_root: Path) -> dict[str, Any]:
    return {
        "ok": True,
        "high": 0,
        "medium": 0,
        "demo": True,
        "scanners": [{"tool": "demo (simulado)", "status": "PASS", "high": 0, "medium": 0,
                      "low": 0}],
    }


def demo_orchestrator_factory(delay_seconds: float = 1.2):
    agents_by_root: dict[Path, DemoAgents] = {}

    def factory(repo_root: Path, model: str | None = None) -> FactoryOrchestrator:
        runner = agents_by_root.setdefault(repo_root, DemoAgents(repo_root, delay_seconds))
        return FactoryOrchestrator(
            repo_root=repo_root,
            agent_runner=runner,
            verification_runner=demo_verifier,
            security_runner=demo_security,
            model_override="demo-simulado",
        )

    return factory
