#!/usr/bin/env python3
"""Rebuild the buggy `repo/` checkout of eval tasks from their meta.json.

Fix-commit tasks: archive `parent_commit` and overlay `test_files_overlaid`
from `source_commit`. Injected tasks: archive `base_commit` and apply the
recorded mutation, which must match exactly once. Then run grade.sh once in
the buggy state: it must fail (this also warms the Go build cache, so the
first graded run of a paid session does not pay for compilation).

  python3 eval/rebuild_tasks.py --src ~/GolandProjects/kode SLUG [SLUG ...]

Held-out tasks are refused unless --allow-heldout is given.
Opla Lab addition to the harness2 fork; Apache-2.0.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TASKS = Path(__file__).resolve().parent / "tasks"


def archive(src: Path, commit: str, dest: Path) -> None:
    data = subprocess.run(["git", "archive", commit], cwd=src, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=data, check=True)


def rebuild(slug: str, src: Path, allow_heldout: bool) -> tuple[str, bool, str]:
    tdir = TASKS / slug
    meta = json.loads((tdir / "meta.json").read_text())
    if meta.get("heldout") and not allow_heldout:
        return slug, False, "held-out task refused"
    repo = tdir / "repo"
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir()
    if "parent_commit" in meta:
        archive(src, meta["parent_commit"], repo)
        for f in meta.get("test_files_overlaid", []):
            body = subprocess.run(["git", "show", f"{meta['source_commit']}:{f}"], cwd=src,
                                  capture_output=True, check=True).stdout
            (repo / f).parent.mkdir(parents=True, exist_ok=True)
            (repo / f).write_bytes(body)
    else:
        archive(src, meta["base_commit"], repo)
        m = meta["mutation"]
        target = repo / m["file"]
        text = target.read_text()
        if text.count(m["before"]) != 1:
            return slug, False, f"mutation 'before' matches {text.count(m['before'])} times in {m['file']}"
        target.write_text(text.replace(m["before"], m["after"]))
    g = subprocess.run(["./grade.sh"], cwd=tdir, capture_output=True, text=True, timeout=900)
    if g.returncode == 0:
        return slug, False, "grade.sh passes on the buggy state"
    return slug, True, f"fails on buggy state as expected (exit {g.returncode})"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=Path, help="local clone of the task source repository")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--allow-heldout", action="store_true")
    ap.add_argument("slugs", nargs="+")
    a = ap.parse_args()
    ok = True
    with ThreadPoolExecutor(a.jobs) as pool:
        for slug, good, note in pool.map(lambda s: rebuild(s, a.src.expanduser(), a.allow_heldout), a.slugs):
            print(f"{'ok  ' if good else 'FAIL'} {slug}: {note}", flush=True)
            ok = ok and good
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
