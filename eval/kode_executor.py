#!/usr/bin/env python3
"""Kode executor adapter for the harness2 fork (Opla Lab addition, 2026-12-18).

Runs kode headless (`kode -p <ticket> --output-format json`) inside a copy of
an eval task repo, with kode pointed at any OpenAI-compatible endpoint
(vLLM on RunPod later, a local mock today). Configuration is by environment:

  KODE_BIN            path to kode binary            (default: kode on PATH)
  KODE_ENDPOINT       OpenAI-compatible base URL     (default: http://127.0.0.1:8000/v1)
  KODE_MODEL          model name served there        (default: qwen3-14b-awq)
  KODE_API_KEY_ENV    NAME of env var holding the key (default: KODE_API_KEY)
  KODE_CONTEXT        context window to declare     (default: 65536)

The API key itself is never read, stored, or written by this adapter: the
generated kode config references it by env var name (`api_key_env`), and the
child process inherits the environment.

This is a new file in the fork; no upstream harness2 file is modified.
Apache-2.0, same license as the fork. Fork of google-research/harness2,
modified by Opla Lab.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExecutorConfig:
    kode_bin: str = field(default_factory=lambda: os.environ.get("KODE_BIN", "kode"))
    endpoint: str = field(
        default_factory=lambda: os.environ.get("KODE_ENDPOINT", "http://127.0.0.1:8000/v1")
    )
    model: str = field(default_factory=lambda: os.environ.get("KODE_MODEL", "qwen3-14b-awq"))
    api_key_env: str = field(
        default_factory=lambda: os.environ.get("KODE_API_KEY_ENV", "KODE_API_KEY")
    )
    context_window: int = field(
        default_factory=lambda: int(os.environ.get("KODE_CONTEXT", "65536"))
    )
    timeout_s: int = 900


def write_kode_config(home: Path, cfg: ExecutorConfig) -> Path:
    """Write an isolated kode config under `home/.kode/config.yaml`."""
    cfg_dir = home / ".kode"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    text = (
        "providers:\n"
        "  executor:\n"
        f'    base_url: "{cfg.endpoint}"\n'
        f'    api_key_env: "{cfg.api_key_env}"\n'
        '    cache_mode: "none"\n'
        "models:\n"
        "  main:\n"
        '    provider: "executor"\n'
        f'    model: "{cfg.model}"\n'
        f"    context_window: {cfg.context_window}\n"
        "  fast:\n"
        '    provider: "executor"\n'
        f'    model: "{cfg.model}"\n'
        f"    context_window: {cfg.context_window}\n"
        "remote:\n"
        '  mode: "local"\n'
    )
    path = cfg_dir / "config.yaml"
    path.write_text(text)
    return path


def _parse_usage(stdout: str) -> dict | None:
    """Extract token usage from kode's --output-format json result."""
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        usage = obj.get("usage")
        if isinstance(usage, dict):
            return {
                "input_tokens": usage.get(
                    "input", usage.get("input_tokens", usage.get("prompt_tokens"))
                ),
                "cached_tokens": usage.get("cached", usage.get("cached_tokens")),
                "output_tokens": usage.get(
                    "output", usage.get("output_tokens", usage.get("completion_tokens"))
                ),
                "cost_usd_reported": obj.get("cost_usd"),
                "num_turns": obj.get("num_turns"),
            }
    return None


EDIT_TOOLS = {"edit_file", "write_file"}
DENIED_MARKERS = ("not approved", "requires interactive approval", "was denied", "denied by")


def stream_metrics(stdout: str) -> dict:
    """Behavior metrics from kode's --output-format stream-json events.

    tool_calls: tool_use events; first_edit_call: 1-based index of the first
    edit_file/write_file call (None if the agent never edited); denied: tool
    results reporting a refused permission; tool_errors: tool results flagged
    is_error. Notes kode appends to a result just before sending it (such as
    step budget notes) are not in these events.
    """
    m = {"tool_calls": 0, "first_edit_call": None, "denied": 0, "tool_errors": 0}
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "tool_use":
            m["tool_calls"] += 1
            if m["first_edit_call"] is None and ev.get("name") in EDIT_TOOLS:
                m["first_edit_call"] = m["tool_calls"]
        elif ev.get("type") == "tool_result":
            content = str(ev.get("content", ""))
            m["tool_errors"] += bool(ev.get("is_error"))
            m["denied"] += any(k in content.lower() for k in DENIED_MARKERS)
    return m


def run_task(
    task_dir: Path,
    cfg: ExecutorConfig,
    *,
    heldout: bool = False,
    keep_workdir: bool = False,
    tmp_root: str | None = None,
    extra_args: list[str] | None = None,
    output_format: str = "json",
) -> dict:
    """Run one eval task end to end: copy, kode headless, grade.

    task_dir must contain ticket.md, grade.sh, and repo/ (buggy checkout).
    Returns a JSON-serialisable record; never raises for agent/grade failure.
    """
    slug = task_dir.name
    ticket = (task_dir / "ticket.md").read_text()
    tmp = Path(tempfile.mkdtemp(prefix=f"eval-{slug}-", dir=tmp_root))
    work = tmp / "task"
    shutil.copytree(task_dir, work)
    home = tmp / "home"
    home.mkdir()
    write_kode_config(home, cfg)

    env = dict(os.environ)
    env["HOME"] = str(home)
    env.setdefault(cfg.api_key_env, "local-no-key")

    start = time.time()
    agent_exit, timed_out, stdout, stderr = None, False, "", ""
    try:
        r = subprocess.run(
            [cfg.kode_bin, *(extra_args or []), "-p", ticket, "--output-format", output_format],
            cwd=work / "repo",
            capture_output=True,
            text=True,
            timeout=cfg.timeout_s,
            env=env,
        )
        agent_exit, stdout, stderr = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        timed_out = True
        stdout = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = (e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
    agent_s = time.time() - start

    grade_start = time.time()
    try:
        g = subprocess.run(
            ["./grade.sh"], cwd=work, capture_output=True, text=True, timeout=600
        )
        grade_exit = g.returncode
    except subprocess.TimeoutExpired:
        grade_exit = -1
    grade_s = time.time() - grade_start

    usage = _parse_usage(stdout)
    rec = {
        "slug": slug,
        "heldout": heldout,
        "pass": grade_exit == 0,
        "grade_exit": grade_exit,
        "agent_exit": agent_exit,
        "agent_timed_out": timed_out,
        "agent_duration_s": round(agent_s, 1),
        "grade_duration_s": round(grade_s, 1),
        "duration_s": round(agent_s + grade_s, 1),
        "usage": usage,
        "behavior": stream_metrics(stdout) if output_format == "stream-json" else None,
        "stdout_tail": stdout[-2000:],
        "stderr_tail": stderr[-2000:],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    if not keep_workdir:
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        rec["workdir"] = str(tmp)
    return rec


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task_dir")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--heldout", action="store_true")
    a = ap.parse_args()
    cfg = ExecutorConfig(timeout_s=a.timeout)
    print(json.dumps(run_task(Path(a.task_dir), cfg, heldout=a.heldout), indent=2))
