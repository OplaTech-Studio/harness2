# Rebuilding the eval task checkouts

This directory intentionally does **not** commit the per-task `repo/`
checkouts (41 of them, ~111MB total). Each task directory contains only
`ticket.md`, `grade.sh`, and `meta.json`. The buggy repo state is fully
reproducible from `meta.json`:

- **Fix-commit tasks** (from kode / memory-zone history): `meta.json` records
  `source_commit` (the fix) and `parent_commit` (the buggy state), plus
  `test_files_overlaid` — the fix's test files that were copied onto the
  parent checkout so the grading test exists and fails. Rebuild: clone the
  source repo, check out `parent_commit` into `repo/`, overlay the listed
  test files from `source_commit`.
- **Injected-bug tasks** (`inj-*` / `mz-*` injected): `meta.json` records the
  base commit and the exact mutation that was applied. Rebuild: check out the
  base commit into `repo/` and re-apply the mutation described in `meta.json`.
  The mutation is deliberately not mentioned in `ticket.md`.

`build_tasks.py` in this directory automates the original construction and
the fail->pass verification of every task; adapt its paths to your machine.

## grade.sh toolchain paths

`grade.sh` scripts currently point at the Go toolchain and caches on the
machine where the tasks were built (`$HOME/workspace/.kode-try/go/bin/go`,
`$HOME/workspace/harness-eval/.gocache`). On RunPod or a Mac, adjust those
paths (or install Go at the same location) before running. Memory-zone tasks
additionally need their Python venv / node setup as noted in `eval/README.md`.

## Layout

- `tasks.txt` — 27 optimization tasks the editor may see.
- `heldout.txt` — 14 held-out tasks; do not expose these to the editor loop,
  they exist to detect overfitting.
- `run.py` — runner: copies a task repo to a temp dir, runs the agent
  command, grades, appends JSONL results. `--mock` grades the buggy state
  without an agent (should fail).
