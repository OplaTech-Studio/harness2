#!/usr/bin/env python3
"""Kode as a Harbor installed agent for Terminal-Bench (Opla Lab addition).

Terminal-Bench is the SECONDARY benchmark in this fork: external
comparability only. The primary optimization signal remains the kode /
memory-zone eval tasks in eval/tasks + eval/heldout.

Harbor (the framework Terminal-Bench runs on) integrates CLI agents by
installing them inside the task container and running them headless
(BaseInstalledAgent). This module follows that interface:

    harbor run -d terminal-bench/terminal-bench@4.1.0 \
        --agent eval.terminal_bench.kode_agent:KodeAgent \
        -m deepseek/deepseek-v4-flash-0731

Configuration is by environment / agent kwargs, reusing the patterns from
eval/kode_executor.py:
  KODE_ENDPOINT   OpenAI-compatible base URL reachable FROM the container
  KODE_MODEL      model name (or Harbor -m)
  KODE_API_KEY_ENV  NAME of env var holding the key (never the value)
  KODE_MAX_TURNS  hard request cap per task (default 25; a 15 cap proved
                  binding in kode-eval baselines, 2026-12-18)
  KODE_TIMEOUT_S  per-task timeout seconds (default 1800; Terminal-Bench
                  tasks are long-horizon, unlike kode-eval's 240-360s)

The prompt is kept byte-stable across tasks (instruction appended last) so
provider prefix caching hits, which measured 87-90% cache hit in baselines.

If Harbor is not installed, importing this module still works: the agent
class degrades to a plain object and `dry_run()` exercises the command
construction + result parsing against a mock, which is how CI/tests verify
the adapter without Docker. A real Terminal-Bench run needs Docker (or a
Harbor cloud environment such as Modal/Daytona/E2B); that requirement is
documented in eval/terminal_bench/README.md, not hidden.

New file in the fork; no upstream harness2 file is modified.
Apache-2.0. Fork of google-research/harness2, modified by Opla Lab.
Terminal-Bench and Harbor are Apache-2.0 (harbor-framework); this adapter
does not vendor their dataset — Harbor fetches it at run time.
"""
from __future__ import annotations

import json
import os
import shlex
import time
from dataclasses import dataclass, field

try:  # Harbor present: real integration.
    from harbor.agents.installed.base import BaseInstalledAgent
    from harbor.environments.base import BaseEnvironment
    from harbor.models.agent.context import AgentContext

    _HAS_HARBOR = True
except Exception:  # Harbor absent: importable stub for tests/dry-run.
    BaseInstalledAgent = object  # type: ignore[assignment,misc]
    BaseEnvironment = object  # type: ignore[assignment,misc]
    AgentContext = object  # type: ignore[assignment,misc]
    _HAS_HARBOR = False


# Byte-stable prompt prefix: identical for every task so the provider's
# prefix cache hits. Task instruction is appended after it, never before.
PROMPT_PREFIX = (
    "You are kode, a coding agent working in a Linux terminal. "
    "Complete the task below in the current working directory. "
    "Work directly: inspect, edit, and verify with commands. "
    "Do not ask questions; there is no user to answer. "
    "Run verification commands bare (no cd prefix, no pipes) so they are "
    "not denied. Stop when the task is verifiably done.\n\nTask:\n"
)


@dataclass
class KodeTBConfig:
    endpoint: str = field(
        default_factory=lambda: os.environ.get(
            "KODE_ENDPOINT", "http://host.docker.internal:8000/v1"
        )
    )
    model: str = field(
        default_factory=lambda: os.environ.get(
            "KODE_MODEL", "deepseek/deepseek-v4-flash-0731"
        )
    )
    api_key_env: str = field(
        default_factory=lambda: os.environ.get("KODE_API_KEY_ENV", "KODE_API_KEY")
    )
    max_turns: int = field(
        default_factory=lambda: int(os.environ.get("KODE_MAX_TURNS", "25"))
    )
    timeout_s: int = field(
        default_factory=lambda: int(os.environ.get("KODE_TIMEOUT_S", "1800"))
    )
    kode_install_url: str = field(
        default_factory=lambda: os.environ.get(
            "KODE_INSTALL_URL",
            "https://github.com/OplaTech-Studio/kode/releases/latest",
        )
    )


def build_prompt(instruction: str) -> str:
    return PROMPT_PREFIX + instruction.strip() + "\n"


def build_run_command(cfg: KodeTBConfig, instruction: str) -> str:
    """Headless kode invocation inside the task container."""
    prompt = shlex.quote(build_prompt(instruction))
    return (
        f"KODE_ENDPOINT={shlex.quote(cfg.endpoint)} "
        f"KODE_MODEL={shlex.quote(cfg.model)} "
        f"timeout {cfg.timeout_s} kode -p {prompt} "
        f"--output-format json --permission-mode acceptEdits "
        f"--max-turns {cfg.max_turns}"
    )


def parse_result(stdout: str, *, duration_s: float, exit_code: int | None) -> dict:
    """Parse kode --output-format json into a benchmark record."""
    usage = None
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        u = obj.get("usage")
        if isinstance(u, dict):
            usage = {
                "input_tokens": u.get("input", u.get("input_tokens")),
                "cached_tokens": u.get("cached", u.get("cached_tokens")),
                "output_tokens": u.get("output", u.get("output_tokens")),
                "num_turns": obj.get("num_turns"),
                "cost_usd_reported": obj.get("cost_usd"),
            }
            break
    return {
        "agent": "kode",
        "benchmark": "terminal-bench",
        "role": "secondary",
        "exit_code": exit_code,
        "duration_s": round(duration_s, 1),
        "usage": usage,
        "stdout_tail": stdout[-2000:],
    }


class KodeAgent(BaseInstalledAgent):  # type: ignore[valid-type,misc]
    """Harbor installed agent: kode CLI inside the task container."""

    def __init__(self, *args, **kwargs):
        self.cfg = KodeTBConfig(
            **{k: v for k, v in kwargs.items() if k in KodeTBConfig.__dataclass_fields__}
        )
        if _HAS_HARBOR:
            try:
                super().__init__(*args, **kwargs)
            except TypeError:
                super().__init__()

    def name(self) -> str:
        return "kode"

    async def install(self, environment) -> None:  # BaseEnvironment
        # kode ships as a single static binary; fetch the release build.
        await self.exec_as_root(
            environment,
            "apt-get update -qq && apt-get install -y -qq curl ca-certificates "
            f"&& curl -fsSL {shlex.quote(self.cfg.kode_install_url)} -o /tmp/kode "
            "&& install -m 0755 /tmp/kode /usr/local/bin/kode && kode --version",
        )

    async def run(self, instruction: str, environment, context) -> None:
        start = time.time()
        result = await self.exec_as_agent(
            environment, build_run_command(self.cfg, instruction)
        )
        stdout = getattr(result, "stdout", "") or ""
        record = parse_result(
            stdout,
            duration_s=time.time() - start,
            exit_code=getattr(result, "return_code", None),
        )
        # Surface usage to Harbor context when the fields exist.
        usage = record.get("usage") or {}
        for attr, key in (
            ("n_input_tokens", "input_tokens"),
            ("n_output_tokens", "output_tokens"),
            ("cost_usd", "cost_usd_reported"),
        ):
            if usage.get(key) is not None and hasattr(context, attr):
                setattr(context, attr, usage[key])
        if hasattr(context, "metadata"):
            try:
                context.metadata["kode_record"] = record
            except Exception:
                pass


def dry_run() -> dict:
    """Exercise command construction + parsing without Docker/Harbor."""
    cfg = KodeTBConfig()
    cmd = build_run_command(cfg, "Create hello.txt containing 'hi'.")
    mock_stdout = json.dumps(
        {
            "usage": {"input_tokens": 12000, "cached_tokens": 10000,
                      "output_tokens": 800},
            "num_turns": 6,
            "cost_usd": 0.0,
        }
    )
    record = parse_result(mock_stdout, duration_s=42.0, exit_code=0)
    assert "--max-turns 25" in cmd, cmd
    assert "--permission-mode acceptEdits" in cmd, cmd
    assert record["usage"]["num_turns"] == 6
    assert build_prompt("x").startswith(PROMPT_PREFIX)
    return {"command": cmd, "record": record, "has_harbor": _HAS_HARBOR}


if __name__ == "__main__":
    print(json.dumps(dry_run(), indent=2))
