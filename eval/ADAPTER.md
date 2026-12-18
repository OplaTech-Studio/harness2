# Kode executor adapter + eval loop (stage 3)

Fork of google-research/harness2, modified by Opla Lab. Everything in this
stage is new files under `eval/`; no upstream harness2 file is modified.
Upstream executor substrates live in `harness2/substrate/` (OpenCode, Codex)
behind the `Substrate` protocol in `harness2/substrate/base.py`; model calls
for editor/judge go through Vertex AI (`harness2/config.py`,
`harness2/cli/bridge.py`). This adapter deliberately does **not** plug into
that loop yet: it is the standalone measurement path for kode, so the
experiment can run before any upstream surgery.

## Pieces

- `kode_executor.py` — runs one task: copies the task dir, writes an isolated
  kode config (endpoint + model + `api_key_env` name only, never a key),
  runs `kode -p <ticket> --output-format json` in the repo copy with a
  per-task timeout, captures stdout/stderr/exit code, parses token usage
  from kode's JSON result (`usage.input/cached/output`, `num_turns`,
  `cost_usd`), then grades with the task's `grade.sh`.
- `loop.py` — rounds of (optimization tasks + held-out tasks), round report
  JSON per round, `results.jsonl`, `best.json` (best variant snapshot, not
  last), stopping rules, cost accounting.
- `test_stopping.py` — unit tests for the stopping rules.
- `mock_model.py` — scripted OpenAI-compatible mock for dry tests.

## Configuration (environment)

| var | default | meaning |
|---|---|---|
| `KODE_BIN` | `kode` | kode binary path |
| `KODE_ENDPOINT` | `http://127.0.0.1:8000/v1` | OpenAI-compatible base URL |
| `KODE_MODEL` | `qwen3-14b-awq` | model name served at the endpoint |
| `KODE_API_KEY_ENV` | `KODE_API_KEY` | NAME of env var holding the key |
| `KODE_CONTEXT` | `65536` | context window declared to kode |
| `EVAL_TMP_ROOT` | system temp | where task copies are made |

## Pointing at RunPod vLLM later

On the pod, serve the model and run the loop next to it (no public endpoint
needed):

```sh
vllm serve Qwen/Qwen3-14B-AWQ --port 8000 --max-model-len 65536
KODE_ENDPOINT=http://127.0.0.1:8000/v1 KODE_MODEL=Qwen/Qwen3-14B-AWQ \
  python3 eval/loop.py --heldout-all --rounds 8 --gpu-usd-per-hour 0.72
```

Before that: rebuild task `repo/` checkouts (see REBUILD.md), fix `grade.sh`
toolchain paths for the pod, recreate the memory-zone venv, install kode.

## Stopping rules (first hit wins, checked after each round)

1. Max rounds (default 8).
2. Max wall time (default 6h — the GPU budget).
3. No improvement: 3 consecutive rounds without >2pp pass-rate gain over
   best-so-far. Small new highs still count as stale but raise the bar.
4. Held-out pass rate dropped below its best-so-far (overfitting signal).

`best.json` always holds the best round (optimization pass rate, held-out
tiebreak), never just the last.

## Cost fields (per round report)

`executor_tokens` (input+output summed from kode usage), `wall_s`,
`gpu_usd_per_hour`, `est_gpu_cost_usd`, `pass_rate_per_dollar`,
`pass_rate`, `heldout_pass_rate`. Per task in `results.jsonl`: pass/fail,
grade/agent exit codes, timeout flag, durations, usage.

## Editor step: stub by design

The loop never edits the harness. After each non-final round it writes
`proposal.md` in the run directory; a human, agy, or Muse reads
`round-N.json`, writes the next variant proposal, applies the harness
change, and re-runs. Semi-automatic on purpose: no subscription account is
used as an automated backend.

## Dry-test evidence (2026-12-18, mock model, Muse's VM)

- `test_stopping.py`: 9/9 passed (max rounds, max wall, no-improvement,
  small-gain-stale, gain-resets, held-out drop/stable, best-not-last).
- Loop round on 2 optimization + 1 held-out task against `mock_model.py`:
  kode launched headless, endpoint config worked, usage parsed
  (2000 input / 100 output tokens per task), JSONL + round report +
  best.json written, 0/2 passed as expected (mock attempts no fix),
  est. GPU cost field populated at $0.72/h.
- Timeout: hanging endpoint + 3s timeout → `agent_timed_out: true`,
  grading still ran, record written.

## Stub vs real

Real: executor, grading, JSONL/report/best snapshots, stopping rules, cost
accounting. Stub: editor proposal step (file interface only), harness
variant application (manual), upstream harness2 editor/composer integration
(not touched). Next: baseline round against a real endpoint on RunPod.
