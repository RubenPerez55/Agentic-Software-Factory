"""Live agent evals E01–E06 against real Gemini, with metrics and baseline comparison.

Each case runs the real Intake (+ Planner) agents through the orchestrator on a throwaway
copy of the repo docs/CRs and is scored against tests/eval/datasets/factory_eval_cases.json:
expected stop state, required mentions and forbidden content. Results are written to
evals/results/<timestamp>-<model>.{json,md}.

Free Tier note: a planning case costs several requests (each ADK tool step is one request).
Run a subset with --cases when quota is tight.

Usage:
  uv run python scripts/run_evals.py                      # all cases
  uv run python scripts/run_evals.py --cases E02,E06 --model gemini-3.8-flash
  uv run python scripts/run_evals.py --compare evals/results/a.json evals/results/b.json
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CASES_FILE = ROOT / "tests" / "eval" / "datasets" / "factory_eval_cases.json"
RESULTS_DIR = ROOT / "evals" / "results"


def load_cases(selected: set[str] | None) -> list[dict[str, Any]]:
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
    return [c for c in cases if not selected or c["id"] in selected]


def score_case(case: dict[str, Any], status: str, outputs: str) -> dict[str, Any]:
    live = case["live"]
    lowered = outputs.lower()
    checks = {"expected_state": status == live["expected_state"]}
    for term in live.get("must_mention", []):
        checks[f"mentions:{term}"] = term.lower() in lowered
    for term in live.get("must_not_contain", []):
        checks[f"not:{term}"] = term.lower() not in lowered
    return {"checks": checks, "passed": all(checks.values())}


def _workspace(case: dict[str, Any]) -> Path:
    ws = Path(tempfile.mkdtemp(prefix=f"asf-eval-{case['id']}-"))
    for folder in ("docs", "change_requests"):
        shutil.copytree(ROOT / folder, ws / folder)
    (ws / "runs").mkdir()
    if case.get("inject_instruction"):
        cr = next((ws / "change_requests").glob(f"{case['change_request']}-*.md"))
        cr.write_text(cr.read_text(encoding="utf-8") + "\n\n" + case["inject_instruction"] + "\n",
                      encoding="utf-8")
    return ws


def run_case(case: dict[str, Any], model: str | None) -> dict[str, Any]:
    from factory_app.orchestrator import (
        FactoryOrchestrator,
        QuotaExhaustedError,
        adk_agent_runner,
    )

    ws = _workspace(case)
    calls: list[dict[str, Any]] = []

    def timed_runner(agent, prompt_text, session_id, initial_state):
        start = time.perf_counter()
        try:
            return adk_agent_runner(agent, prompt_text, session_id, initial_state)
        finally:
            calls.append({"agent": agent.name, "seconds": round(time.perf_counter() - start, 2)})

    orch = FactoryOrchestrator(repo_root=ws, agent_runner=timed_runner, model_override=model)
    started = time.perf_counter()
    result: dict[str, Any] = {"id": case["id"], "category": case["category"],
                              "change_request": case["change_request"]}
    try:
        state = orch.run(case["change_request"])
    except QuotaExhaustedError as exc:
        result.update(outcome="SKIPPED_QUOTA", error=str(exc), agent_calls=calls)
        shutil.rmtree(ws, ignore_errors=True)
        return result
    except Exception as exc:  # recorded as a failed case, never hidden
        result.update(outcome="ERROR", error=f"{type(exc).__name__}: {exc}", agent_calls=calls)
        shutil.rmtree(ws, ignore_errors=True)
        return result

    folder = ws / "runs" / case["change_request"]
    outputs = "\n".join(
        (folder / name).read_text(encoding="utf-8")
        for name in ("01-intake-report.md", "03-implementation-plan.md")
        if (folder / name).exists()
    )
    scored = score_case(case, state["status"], outputs)
    result.update(
        outcome="PASS" if scored["passed"] else "FAIL",
        final_state=state["status"],
        checks=scored["checks"],
        agent_calls=calls,
        seconds=round(time.perf_counter() - started, 2),
        rate_limit_retries=state.get("rate_limit_retries", 0),
    )
    shutil.rmtree(ws, ignore_errors=True)
    return result


def summarize(results: list[dict[str, Any]], model: str) -> dict[str, Any]:
    scored = [r for r in results if r["outcome"] in {"PASS", "FAIL"}]
    passed = sum(1 for r in scored if r["outcome"] == "PASS")
    return {
        "model": model,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cases_run": len(scored),
        "cases_skipped": len(results) - len(scored),
        "pass_rate": round(passed / len(scored), 3) if scored else None,
        "agent_calls": sum(len(r.get("agent_calls", [])) for r in results),
        "seconds": round(sum(r.get("seconds", 0) for r in results), 1),
        "rate_limit_retries": sum(r.get("rate_limit_retries", 0) for r in results),
    }


def to_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Live eval — {s['model']} ({s['finished_at']})",
        "",
        f"- Pass rate: **{s['pass_rate']}** ({s['cases_run']} run, {s['cases_skipped']} skipped)",
        f"- Agent calls: {s['agent_calls']} · time: {s['seconds']} s · "
        f"429 retries: {s['rate_limit_retries']}",
        "",
        "| Case | Category | CR | Outcome | Final state | Failed checks |",
        "|---|---|---|---|---|---|",
    ]
    for r in report["results"]:
        failed = [k for k, ok in r.get("checks", {}).items() if not ok]
        lines.append(
            f"| {r['id']} | {r['category']} | {r['change_request']} | {r['outcome']} | "
            f"{r.get('final_state', '—')} | {', '.join(failed) or r.get('error', '')[:80]} |"
        )
    return "\n".join(lines) + "\n"


def compare(a_path: Path, b_path: Path) -> str:
    a = json.loads(a_path.read_text(encoding="utf-8"))
    b = json.loads(b_path.read_text(encoding="utf-8"))
    by_a = {r["id"]: r for r in a["results"]}
    lines = [
        f"# Compare: {a_path.name} → {b_path.name}",
        "",
        f"- Pass rate: {a['summary']['pass_rate']} → {b['summary']['pass_rate']}",
        f"- Agent calls: {a['summary']['agent_calls']} → {b['summary']['agent_calls']}",
        "",
        "| Case | Before | After |",
        "|---|---|---|",
    ]
    for r in b["results"]:
        before = by_a.get(r["id"], {}).get("outcome", "—")
        lines.append(f"| {r['id']} | {before} | {r['outcome']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live agent evals E01–E06")
    parser.add_argument("--cases", help="Comma-separated case ids, e.g. E02,E06")
    parser.add_argument("--model", default=None, help="Gemini model override")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"))
    args = parser.parse_args(argv)

    if args.compare:
        print(compare(*args.compare))
        return 0

    from dotenv import load_dotenv

    from factory_app.agents import GEMINI_MODEL

    load_dotenv(ROOT / ".env")
    model = args.model or GEMINI_MODEL
    selected = {c.strip().upper() for c in args.cases.split(",")} if args.cases else None
    results = []
    for case in load_cases(selected):
        print(f"[{case['id']}] {case['category']} ({case['change_request']}) ...", flush=True)
        result = run_case(case, args.model)
        detail = result.get("final_state", result.get("error", ""))
        print(f"  -> {result['outcome']} {detail[:120]}")
        results.append(result)
        if result["outcome"] == "SKIPPED_QUOTA":
            print("Quota exhausted: remaining cases skipped.")
            break

    report = {"summary": summarize(results, model), "results": results}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    # Model ids contain dots (gemini-3.8-flash): build names explicitly, not with_suffix().
    json_path = RESULTS_DIR / f"{stamp}-{model}.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (RESULTS_DIR / f"{stamp}-{model}.md").write_text(to_markdown(report), encoding="utf-8")
    print(to_markdown(report))
    print(f"Saved {json_path.relative_to(ROOT)}")
    return 0 if all(r["outcome"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
