#!/usr/bin/env python3
"""Eval loop with stopping rules and cost accounting (Opla Lab addition).

One round = run the optimization task list once with the current harness
variant, then the held-out list, then write a round report JSON. Between
rounds an editor (human, agy, or Muse — semi-automatic by design, never a
subscription backend) reads the report and writes the next variant proposal
to `proposal.md` in the run directory. This loop never edits the harness
itself; it measures, accounts, and decides when to stop.

Stopping rules (checked after each round, first hit wins):
  1. max rounds reached            (default 8)
  2. max wall time reached         (default 6h, GPU pod budget)
  3. no improvement: 3 consecutive rounds without >2pp pass-rate gain
     over the best-so-far optimization pass rate
  4. held-out pass rate dropped below its best-so-far (overfitting signal)

The best variant snapshot (by optimization pass rate, held-out as tiebreak)
is always kept in `best.json`, never just the last round.

Cost: per round records executor tokens (when kode reports usage), wall
time, estimated GPU cost at --gpu-usd-per-hour (default 0.72, RunPod
RTX PRO 4500), and pass-rate-per-dollar.

Dry run with a mock model:
  python3 loop.py --tasks auto-glob-no-match hook-timeout-cap --rounds 1

New file in the fork; no upstream harness2 file is modified. Apache-2.0.
Fork of google-research/harness2, modified by Opla Lab.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from kode_executor import ExecutorConfig, run_task

EVAL_DIR = Path(__file__).resolve().parent


@dataclass
class StoppingRules:
    max_rounds: int = 8
    max_wall_s: float = 6 * 3600
    patience: int = 3
    min_gain_pp: float = 2.0  # percentage points


def check_stopping(history: list[dict], rules: StoppingRules, elapsed_s: float) -> str | None:
    """Return a stop reason or None. Pure function, unit-tested.

    history: round reports in order, each with pass_rate and heldout_pass_rate
    (fractions 0..1; heldout may be None if not run that round).
    """
    if not history:
        return None
    if len(history) >= rules.max_rounds:
        return f"max_rounds ({rules.max_rounds}) reached"
    if elapsed_s >= rules.max_wall_s:
        return f"max_wall_time ({rules.max_wall_s:.0f}s) reached"

    rates = [h["pass_rate"] for h in history]
    # Scan with best-so-far: a round resets patience only if it beats the
    # previous best by more than min_gain_pp. Small new highs still count
    # as stale, but raise the bar for the next round.
    best = rates[0]
    stale = 0
    for r in rates[1:]:
        if (r - best) * 100 > rules.min_gain_pp:
            stale = 0
        else:
            stale += 1
        best = max(best, r)
    if stale >= rules.patience:
        return (
            f"no improvement: {stale} rounds without >{rules.min_gain_pp}pp gain "
            f"over best pass rate {best:.1%}"
        )

    held = [h["heldout_pass_rate"] for h in history if h.get("heldout_pass_rate") is not None]
    if len(held) >= 2 and held[-1] < max(held[:-1]):
        return (
            f"held-out pass rate dropped: {held[-1]:.1%} < best {max(held[:-1]):.1%} "
            "(overfitting signal)"
        )
    return None


def best_round(history: list[dict]) -> dict | None:
    if not history:
        return None
    return max(
        history,
        key=lambda h: (h["pass_rate"], h.get("heldout_pass_rate") or 0.0),
    )


def load_list(name: str) -> list[str]:
    p = EVAL_DIR / name
    return [l.strip() for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def find_task(slug: str) -> tuple[Path, bool]:
    for sub, held in (("tasks", False), ("heldout", True)):
        cand = EVAL_DIR / sub / slug
        if cand.is_dir():
            return cand, held
    raise FileNotFoundError(f"task not found: {slug}")


def run_round(
    round_no: int,
    slugs: list[str],
    heldout_slugs: list[str],
    cfg: ExecutorConfig,
    gpu_usd_per_hour: float,
    tmp_root: str | None,
) -> dict:
    start = time.time()
    records = []
    for slug in slugs:
        task_dir, held = find_task(slug)
        records.append(run_task(task_dir, cfg, heldout=held, tmp_root=tmp_root))
    held_records = []
    for slug in heldout_slugs:
        task_dir, _ = find_task(slug)
        held_records.append(run_task(task_dir, cfg, heldout=True, tmp_root=tmp_root))

    wall = time.time() - start
    passed = sum(r["pass"] for r in records)
    held_passed = sum(r["pass"] for r in held_records)
    tokens = sum(
        (r["usage"] or {}).get("input_tokens") or 0 for r in records + held_records
    ) + sum((r["usage"] or {}).get("output_tokens") or 0 for r in records + held_records)
    gpu_cost = wall / 3600 * gpu_usd_per_hour
    pass_rate = passed / len(records) if records else 0.0
    return {
        "round": round_no,
        "variant": f"round-{round_no}",
        "tasks": len(records),
        "passed": passed,
        "pass_rate": pass_rate,
        "heldout_tasks": len(held_records),
        "heldout_passed": held_passed,
        "heldout_pass_rate": (held_passed / len(held_records)) if held_records else None,
        "wall_s": round(wall, 1),
        "executor_tokens": tokens or None,
        "gpu_usd_per_hour": gpu_usd_per_hour,
        "est_gpu_cost_usd": round(gpu_cost, 4),
        "pass_rate_per_dollar": round(pass_rate / gpu_cost, 3) if gpu_cost > 0 else None,
        "records": records,
        "heldout_records": held_records,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tasks", nargs="*", help="optimization task slugs (default: tasks.txt)")
    ap.add_argument("--heldout-tasks", nargs="*", help="held-out slugs (default: none; pass --heldout-all for heldout.txt)")
    ap.add_argument("--heldout-all", action="store_true")
    ap.add_argument("--rounds", type=int, default=8)
    ap.add_argument("--max-wall-hours", type=float, default=6.0)
    ap.add_argument("--patience", type=int, default=3)
    ap.add_argument("--min-gain-pp", type=float, default=2.0)
    ap.add_argument("--gpu-usd-per-hour", type=float, default=0.72)
    ap.add_argument("--timeout", type=int, default=900, help="per-task agent timeout s")
    ap.add_argument("--out", default=str(EVAL_DIR / "runs" / time.strftime("%Y%m%d-%H%M%S")))
    ap.add_argument("--tmp-root", default=os.environ.get("EVAL_TMP_ROOT"))
    a = ap.parse_args()

    slugs = a.tasks if a.tasks else load_list("tasks.txt")
    held_slugs = load_list("heldout.txt") if a.heldout_all else (a.heldout_tasks or [])
    rules = StoppingRules(
        max_rounds=a.rounds,
        max_wall_s=a.max_wall_hours * 3600,
        patience=a.patience,
        min_gain_pp=a.min_gain_pp,
    )
    cfg = ExecutorConfig(timeout_s=a.timeout)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    history: list[dict] = []
    loop_start = time.time()
    stop_reason = None
    for round_no in range(1, rules.max_rounds + 1):
        report = run_round(round_no, slugs, held_slugs, cfg, a.gpu_usd_per_hour, a.tmp_root)
        history.append(report)
        (out / f"round-{round_no}.json").write_text(json.dumps(report, indent=2))
        with open(out / "results.jsonl", "a") as f:
            for r in report["records"] + report["heldout_records"]:
                f.write(json.dumps({"round": round_no, **{k: v for k, v in r.items() if k not in ("stdout_tail", "stderr_tail")}}) + "\n")
        print(
            f"round {round_no}: {report['passed']}/{report['tasks']} passed "
            f"({report['pass_rate']:.1%}), held-out "
            f"{report['heldout_passed']}/{report['heldout_tasks']}, "
            f"wall {report['wall_s']}s, est GPU ${report['est_gpu_cost_usd']}"
        )
        stop_reason = check_stopping(history, rules, time.time() - loop_start)
        if stop_reason:
            print(f"STOP: {stop_reason}")
            break
        # Editor interface stub: a human/agy/Muse writes the next variant
        # proposal here between rounds. The loop itself never edits the harness.
        (out / "proposal.md").write_text(
            f"# Next variant proposal (after round {round_no})\n\n"
            f"Editor: read round-{round_no}.json, write the harness change to try "
            "next, apply it, then re-run loop.py for the next round.\n"
        )

    best = best_round(history)
    summary = {
        "rounds_run": len(history),
        "stop_reason": stop_reason,
        "best_round": best["round"] if best else None,
        "best_pass_rate": best["pass_rate"] if best else None,
        "best_heldout_pass_rate": best.get("heldout_pass_rate") if best else None,
        "total_wall_s": round(time.time() - loop_start, 1),
        "total_est_gpu_cost_usd": round(sum(h["est_gpu_cost_usd"] for h in history), 4),
    }
    (out / "best.json").write_text(json.dumps({"summary": summary, "best": best}, indent=2))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
