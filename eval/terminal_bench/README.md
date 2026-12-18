# Terminal-Bench (secondary benchmark)

Opla Lab addition, 2026-12-18. Fork of google-research/harness2, modified
by Opla Lab. Apache-2.0.

## Role: secondary, not primary

| Benchmark | Role | Why |
|---|---|---|
| kode / memory-zone eval (`eval/tasks`, `eval/heldout`) | **Primary** optimization signal | Real bugs from kode's own history, graded by real tests, cheap per task |
| Terminal-Bench (this directory) | **Secondary** / external comparability | Public, hard, long-horizon terminal tasks; measures general agent ability, not kode-specific regressions |

Do not optimize the harness loop against Terminal-Bench. Run it occasionally
to check that kode improvements generalize beyond home tasks.

## What Terminal-Bench is

Terminal-Bench is a continuous benchmark of hard, containerized terminal
tasks (software, science, ML, operations, security, hardware, media),
hosted by Harbor and the Laude Institute. Current release at time of
writing: **4.1.0, 66 tasks** (2026-11-03). It runs on **Harbor**, the
official evaluation framework; each task is a directory with an instruction,
a Docker environment, a test suite, a reference solution, and `task.toml`.
Grading is by the task's test suite inside the container (reward file).

Sources:
- https://github.com/harbor-framework/terminal-bench (Apache-2.0)
- https://docs.harborframework.com/agents/custom-agents
- https://lizard.build/blog/terminal-bench

License: Terminal-Bench and Harbor are Apache-2.0. This adapter does **not**
vendor the dataset; Harbor fetches it at run time. Benchmark data carries a
canary string and must never enter training corpora.

## How kode plugs in

Harbor integrates CLI agents as *installed agents*: the agent CLI is
installed inside the task container and run headless
(`BaseInstalledAgent.install()` + `run()`). `kode_agent.py` implements that
interface for kode:

```bash
uv tool install harbor          # Python 3.12+
export KODE_ENDPOINT=https://api.nano-gpt.com/api/v1   # reachable FROM container
export KODE_API_KEY=...         # key value only in env, never in repo
harbor run -d terminal-bench/terminal-bench@4.1.0 \
    --agent eval.terminal_bench.kode_agent:KodeAgent \
    -m deepseek/deepseek-v4-flash-0731
```

Defaults chosen from kode-eval baseline findings (2026-12-18):
- **25 max turns** per task (a 15-turn cap was the binding constraint in
  baselines; every task hit it).
- **1800s timeout** per task (Terminal-Bench tasks are long-horizon;
  kode-eval's 240-360s would measure the clock, not the agent).
- **Byte-stable prompt prefix**, instruction appended last, for provider
  prefix-cache hits (87-90% measured in baselines).
- `--permission-mode acceptEdits` (headless `-p` mode otherwise denies edits).

## Requirements and honest limitations

- A real run needs **Docker** locally, or a Harbor cloud environment
  (Modal / Daytona / E2B). The Muse VM has no Docker, so this adapter was
  verified by unit tests + dry-run with a mock result, **not** by a full
  Terminal-Bench run. First real run should be a small subset.
- The model endpoint must be reachable **from inside the task container**;
  a localhost endpoint on the host will not work without host networking.
- kode binary install inside the container assumes a downloadable release
  build (`KODE_INSTALL_URL`); verify against the current kode release
  layout before the first real run.

## Cost warning

Terminal-Bench tasks are long. At DeepSeek-via-NanoGPT subscription pricing
the marginal cost reported in kode-eval baselines was $0, but quota burn is
real: kode-eval tasks used ~0.2-0.45M input tokens each (89% cached).
Terminal-Bench tasks will use several times that. Estimate for a full
66-task run: roughly 30-80M input tokens before cache discount, hours of
wall time. Start with a 5-task subset, measure, then decide.

## Verify the adapter without Docker

```bash
python3 eval/terminal_bench/test_kode_agent.py
python3 eval/terminal_bench/kode_agent.py   # dry-run JSON
```
