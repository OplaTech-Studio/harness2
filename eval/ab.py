#!/usr/bin/env python3
"""Paired A/B runs of kode on eval tasks, built for a short paid GPU session.

Each round runs every task once per arm. The two arms of a task are queued
next to each other, in an order that alternates by round and task, so a run
cut short by the time budget still yields paired data. Real (fix-commit)
tasks are queued before injected ones because they carry the signal.

  python3 eval/ab.py --arm A= --bin A=bin/kode-before \\
      --arm B= --bin B=bin/kode-after \\
      --common "--max-steps 25 --permission-mode auto" \\
      --rounds 3 --workers 6 --budget-min 45 --out runs/step-budget

An arm differs by its kode binary (--bin, e.g. builds of the commits before
and after a harness change), by extra flags, or both. Comparing builds keeps
switches that exist only for the benchmark out of the product.

kode is configured through the KODE_* variables of kode_executor.py. Only
optimization tasks are accepted; held-out tasks are refused.
Results stream to <out>/results.jsonl; <out>/report.md is rewritten after
every job, so an interrupted session still leaves a report.
Opla Lab addition to the harness2 fork; Apache-2.0.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import shlex
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kode_executor import ExecutorConfig, run_task  # noqa: E402

TASKS = Path(__file__).resolve().parent / "tasks"
DEFAULT_TASKS = [
    "init-ask-before-replace", "auto-glob-no-match", "hook-ask-once-webfetch",
    "read-waits-for-hook-rewrite", "hook-timeout-cap", "webfetch-html-bounds",
    "inj-backoff-first-double", "inj-budget-prune-current-turn", "inj-checkpoint-evict-newest",
    "inj-gitignore-negation", "inj-pathguard-git-write", "inj-scrub-sk-token",
]


def is_injected(slug: str) -> bool:
    return json.loads((TASKS / slug / "meta.json").read_text()).get("source") == "injected"


def schedule(tasks: list[str], arms: list[str], rounds: int) -> list[tuple[int, str, str]]:
    ordered = [t for t in tasks if not is_injected(t)] + [t for t in tasks if is_injected(t)]
    jobs = []
    for r in range(1, rounds + 1):
        for i, t in enumerate(ordered):
            order = arms if (r + i) % 2 else list(reversed(arms))
            jobs += [(r, t, a) for a in order]
    return jobs


def summarize(recs: list[dict], arms: list[str]) -> str:
    out = ["# A/B results", ""]
    hdr = "| arm | runs | pass | real | injected | clean exit | timeouts | input tok/run | input tok/pass | tool calls/run | never edited | first edit call (median) | denied |"
    out += [hdr, "|" + "---|" * (hdr.count("|") - 1)]
    for arm in arms:
        rs = [r for r in recs if r["arm"] == arm]
        if not rs:
            continue
        passed = [r for r in rs if r["pass"]]
        real = [r for r in rs if not r["injected"]]
        inj = [r for r in rs if r["injected"]]
        tok = [(r.get("usage") or {}).get("input_tokens") or 0 for r in rs]
        beh = [r.get("behavior") or {} for r in rs]
        edits = [b["first_edit_call"] for b in beh if b.get("first_edit_call")]
        out.append("| {} | {} | {} | {}/{} | {}/{} | {} | {} | {:,.0f} | {} | {:.1f} | {} | {} | {} |".format(
            arm, len(rs), len(passed),
            sum(r["pass"] for r in real), len(real), sum(r["pass"] for r in inj), len(inj),
            sum(r.get("agent_exit") == 0 for r in rs), sum(r.get("agent_timed_out", False) for r in rs),
            statistics.mean(tok) if tok else 0,
            f"{sum(tok) / len(passed):,.0f}" if passed else "-",
            statistics.mean(b.get("tool_calls", 0) for b in beh),
            sum(1 for b in beh if b and b.get("first_edit_call") is None),
            statistics.median(edits) if edits else "-",
            sum(b.get("denied", 0) for b in beh)))
    out += ["", "## Paired outcomes (P pass, . fail, round order)", "", "| task | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for t in dict.fromkeys(r["slug"] for r in recs):
        cells = []
        for arm in arms:
            rs = sorted((r for r in recs if r["slug"] == t and r["arm"] == arm), key=lambda r: r["round"])
            cells.append("".join("P" if r["pass"] else "." for r in rs))
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", action="append", required=True, metavar="NAME=ARGS",
                    help="an arm and the extra kode flags it runs with; repeat for each arm")
    ap.add_argument("--bin", action="append", default=[], metavar="NAME=PATH",
                    help="kode binary of an arm (default: KODE_BIN)")
    ap.add_argument("--common", default="", help="kode flags shared by every arm")
    ap.add_argument("--tasks", nargs="*", default=DEFAULT_TASKS)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--budget-min", type=float, default=45.0, help="stop starting new jobs after this many minutes")
    ap.add_argument("--timeout", type=int, default=480, help="per-task agent timeout, seconds")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report-only", action="store_true", help="rebuild report.md from <out>/results.jsonl")
    a = ap.parse_args()

    arms = {}
    for spec in a.arm:
        name, _, args = spec.partition("=")
        arms[name] = shlex.split(a.common) + shlex.split(args)
    bins = dict(spec.partition("=")[::2] for spec in a.bin)
    for name, path in bins.items():
        if name not in arms or not Path(path).is_file():
            sys.exit(f"--bin {name}={path}: unknown arm or missing binary")
    a.out.mkdir(parents=True, exist_ok=True)
    results, report = a.out / "results.jsonl", a.out / "report.md"
    if a.report_only:
        recs = [json.loads(l) for l in results.read_text().splitlines() if l.strip()]
        report.write_text(summarize(recs, list(arms)))
        print(report.read_text())
        return 0

    for t in a.tasks:
        meta = json.loads((TASKS / t / "meta.json").read_text())
        if meta.get("heldout"):
            sys.exit(f"{t} is a held-out task; ab.py runs optimization tasks only")
        if not (TASKS / t / "repo").is_dir():
            sys.exit(f"{t} has no repo/; run eval/rebuild_tasks.py first")

    jobs = schedule(a.tasks, list(arms), a.rounds)
    deadline = time.time() + a.budget_min * 60
    cfg = ExecutorConfig(timeout_s=a.timeout)
    cfgs = {name: dataclasses.replace(cfg, kode_bin=bins.get(name, cfg.kode_bin)) for name in arms}
    lock, recs, started = threading.Lock(), [], [0]
    (a.out / "plan.json").write_text(json.dumps({"arms": arms, "bins": {n: c.kode_bin for n, c in cfgs.items()},
                                                  "jobs": jobs, "budget_min": a.budget_min,
                                                  "endpoint": cfg.endpoint, "model": cfg.model}, indent=2))

    def work(job):
        rnd, slug, arm = job
        if time.time() > deadline:
            return
        with lock:
            started[0] += 1
            n = started[0]
        print(f"[{time.strftime('%H:%M:%S')}] start {n}/{len(jobs)} round {rnd} {slug} arm {arm}", flush=True)
        rec = run_task(TASKS / slug, cfgs[arm], extra_args=arms[arm], output_format="stream-json")
        rec.update(arm=arm, round=rnd, injected=is_injected(slug))
        rec.pop("stdout_tail", None)
        with lock:
            recs.append(rec)
            with results.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            report.write_text(summarize(recs, list(arms)))
        b = rec.get("behavior") or {}
        print(f"[{time.strftime('%H:%M:%S')}] done  {slug} arm {arm}: {'PASS' if rec['pass'] else 'fail'} "
              f"exit={rec['agent_exit']} {rec['agent_duration_s']}s calls={b.get('tool_calls')} "
              f"first_edit={b.get('first_edit_call')} denied={b.get('denied')}", flush=True)

    try:
        with ThreadPoolExecutor(a.workers) as pool:
            list(pool.map(work, jobs))
    except KeyboardInterrupt:
        print("interrupted; writing the report of finished jobs", flush=True)
    report.write_text(summarize(recs, list(arms)))
    print(report.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
