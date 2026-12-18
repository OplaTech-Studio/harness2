#!/usr/bin/env python3
"""Tests for the Terminal-Bench kode adapter (no Docker/Harbor needed).

Run: python3 -m pytest eval/terminal_bench/test_kode_agent.py
 or: python3 eval/terminal_bench/test_kode_agent.py

Apache-2.0. Fork of google-research/harness2, modified by Opla Lab.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eval.terminal_bench.kode_agent import (  # noqa: E402
    KodeTBConfig,
    build_prompt,
    build_run_command,
    dry_run,
    parse_result,
)


def test_prompt_prefix_stable():
    a, b = build_prompt("task A"), build_prompt("task B")
    # Identical prefix => provider prefix cache can hit across tasks.
    assert a.split("Task:\n")[0] == b.split("Task:\n")[0]


def test_run_command_limits():
    cmd = build_run_command(KodeTBConfig(), "do it")
    assert "--max-turns 25" in cmd  # 15 proved binding in baselines
    assert "timeout 1800" in cmd
    assert "--permission-mode acceptEdits" in cmd
    assert "--output-format json" in cmd


def test_parse_result_usage():
    rec = parse_result(
        '{"usage": {"input_tokens": 100, "cached_tokens": 90,'
        ' "output_tokens": 5}, "num_turns": 3}',
        duration_s=1.5,
        exit_code=0,
    )
    assert rec["usage"]["input_tokens"] == 100
    assert rec["usage"]["num_turns"] == 3
    assert rec["role"] == "secondary"


def test_parse_result_garbage():
    rec = parse_result("not json\n", duration_s=0.1, exit_code=1)
    assert rec["usage"] is None
    assert rec["exit_code"] == 1


def test_dry_run():
    out = dry_run()
    assert out["record"]["usage"]["num_turns"] == 6


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("all tests passed")
