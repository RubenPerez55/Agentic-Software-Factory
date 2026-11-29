"""Concurrent state I/O: a polling reader must not break a writing run (Windows locks)."""

from __future__ import annotations

import shutil
import threading
from pathlib import Path

from factory_app.state import REPO_ROOT, init_run, load_state, save_state


def test_save_and_load_survive_concurrent_polling(tmp_path: Path):
    for folder in ("docs", "change_requests"):
        shutil.copytree(REPO_ROOT / folder, tmp_path / folder)
    (tmp_path / "runs").mkdir()
    state = init_run("CR-001", repo_root=tmp_path)
    stop = threading.Event()
    errors: list[Exception] = []

    def poll():
        while not stop.is_set():
            try:
                load_state("CR-001", tmp_path)
            except Exception as exc:  # pragma: no cover - surfaced by the assert below
                errors.append(exc)

    readers = [threading.Thread(target=poll) for _ in range(3)]
    for t in readers:
        t.start()
    try:
        for i in range(200):
            state["rate_limit_retries"] = i
            save_state(state, tmp_path)
    finally:
        stop.set()
        for t in readers:
            t.join()
    assert errors == []
    assert load_state("CR-001", tmp_path)["rate_limit_retries"] == 199
