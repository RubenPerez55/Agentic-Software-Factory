"""Start the Factory Console (local web UI) at http://127.0.0.1:8765.

Usage:
  uv run python scripts/console.py            # opens the browser
  uv run python scripts/console.py --no-browser --port 8765
"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agentic Software Factory console")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser tab")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Simulated agents on a temporary copy (no Gemini, real repo untouched)",
    )
    args = parser.parse_args(argv)

    import uvicorn
    from dotenv import load_dotenv

    from factory_app.console import create_app

    load_dotenv(ROOT / ".env")
    url = f"http://127.0.0.1:{args.port}"
    if args.demo:
        from factory_app.demo import create_demo_workspace, demo_orchestrator_factory

        workspace = create_demo_workspace(ROOT)
        app = create_app(
            repo_root=workspace, orchestrator_factory=demo_orchestrator_factory(), demo=True
        )
        print(f"DEMO mode: simulated agents, runs written to {workspace}")
    else:
        app = create_app(repo_root=ROOT)
    print(f"Factory Console running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    # Local only: never expose the console (and the ability to sign gates) on the network.
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
