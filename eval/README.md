# Harness eval tasks (giai đoạn 2, mở rộng 2026-12-18)

**41 verified tasks: 27 optimization (eval/tasks/) + 14 held-out (eval/heldout/, ~1/3).**
Breakdown by source: 19 kode fix-commit tasks, 4 memory-zone fix-commit tasks,
18 injected-bug tasks (16 kode HEAD b785acc + 2 memory-zone HEAD).

Each task: `repo/` in buggy state, `ticket.md` symptom-only, `grade.sh`
(relevant tests only, exit 0 = pass), `meta.json`. Every task verified:
grade fails on buggy repo, passes with real fix / injection reverted in a temp
copy; task repos remain buggy.

Fix-commit tasks are the parent commit with the fix's test files overlaid.
Some are "compile-fail starts": overlaid tests reference symbols introduced by
the fix, so buggy state fails at compile time and the visible test hints at the
expected API (original set 5/11, kode-split additions 4/8, mz-graph-shared-query-run
and mz-code-sync-embed-concurrency similar). Injected tasks all fail at runtime,
mutation recorded in meta.json only, never in ticket.

## Tasks (eval/tasks.txt)

| slug | bug | package/module | difficulty | source | verified |
|---|---|---|---|---|---|
| agents-trust-prompt-preview | Project sub-agents trust dialog does not show the agent prompts being trusted | ./internal/slash/ | medium | d2e138d | fail→pass |
| auto-glob-no-match | Auto mode silently allows shell commands with unmatched path globs | ./internal/agent/ | easy | a31e75e | fail→pass |
| background-ask-before-start | Background processes and hook asks can bypass the confirmation dialog | ./internal/tools/ | medium | 0364051 | fail→pass |
| browser-fetch-handler-wait | Browser fetch handlers starting during a wait misuse the wait counter | ./internal/browser/ | medium | 5d9d1eb | fail→pass |
| hook-ask-mcp-single-confirm | Hook ask on an MCP tool opens a second confirmation dialog | ./internal/mcp/ | medium | 805b83c | fail→pass |
| hook-ask-once-webfetch | User is asked twice for one web_fetch when both hook and domain policy ask | ./internal/tools/ | medium | fd481e5 | fail→pass |
| hook-script-retrust | Editing a trusted project hook script does not require re-trust | ./internal/tools/ | hard | 29c8fe7 | fail→pass |
| hook-timeout-cap | Hook timeouts above 10 minutes are accepted in config | ./internal/config/ | easy | 29c8fe7 | fail→pass |
| init-ask-before-replace | /init can replace the root AGENTS.md without asking | ./internal/tools/ | medium | 408c3dc | fail→pass |
| inj-backoff-first-double | Remote sync retry delay starts at twice the intended base | ./internal/memory/remotesync/ | easy | injected | fail→pass |
| inj-budget-prune-current-turn | Context pruning removes tool results from the current turn | ./internal/agent/ | hard | injected | fail→pass |
| inj-checkpoint-evict-newest | Checkpoint size cap evicts the newest turn snapshots instead of the oldest | ./internal/tools/ | hard | injected | fail→pass |
| inj-gitignore-negation | File listing inverts .gitignore rules | ./internal/codeindex/ | medium | injected | fail→pass |
| inj-line-delta-swapped | Edit status line reports added and removed line counts swapped | ./internal/tools/ | easy | injected | fail→pass |
| inj-mode-cycle-skips-auto | Shift+Tab mode cycling skips auto mode | ./internal/agent/ | easy | injected | fail→pass |
| inj-pathguard-git-write | Writes inside the worktree's .git directory are not blocked | ./internal/pathguard/ | medium | injected | fail→pass |
| inj-pinned-cap-exact | Pinned memory rejects a file at exactly the 150-line limit | ./internal/memory/ | easy | injected | fail→pass |
| inj-scrub-sk-token | OpenAI-style sk- keys are not redacted from text sent to the memory server | ./internal/memory/ | medium | injected | fail→pass |
| inj-skill-arguments-prefix | Skill argument substitution also rewrites $ARGUMENTS_DIR and similar names | ./internal/slash/ | easy | injected | fail→pass |
| inj-todo-unknown-field | todo_write silently accepts unknown argument fields | ./internal/tools/ | easy | injected | fail→pass |
| mz-code-sync-creates-project | Code-only repositories never appear in the dashboard project list | backend/app/services/code_index.py (app.test_code) | easy | ac3a498 | fail→pass |
| mz-code-sync-embed-concurrency | /code/sync batches time out embedding chunks one batch at a time | backend/app/services/code_index.py (app.test_code) | medium | d051095 | fail→pass |
| mz-graph-shared-query-run | Concurrent identical code-graph requests each run the full query set | backend/app/services/code_graph.py (app.test_code_graph) | medium | e48f660 | fail→pass |
| mz-kb-doc-folder-collision | Uploading same-named documents from different folders collides | backend/app/services/kb.py (app.test_kb) | medium | injecte | fail→pass |
| read-waits-for-hook-rewrite | File reads race with hook rewrites of the same path | ./internal/tools/ | hard | fc524f2 | fail→pass |
| webfetch-error-body-untrusted | web_fetch HTTP error bodies are shown as trusted text | ./internal/tools/ | medium | 396945c | fail→pass |
| webfetch-html-bounds | web_fetch HTML conversion can blow up on deeply nested pages | ./internal/tools/ | medium | 396945c | fail→pass |

## Held-out (eval/heldout.txt)

Do not show these to the editor during harness optimization; use only to check overfitting.

| slug | bug | package/module | difficulty | source | verified |
|---|---|---|---|---|---|
| codeindex-upload-batches | Code index upload sends oversized batches and fails silently | ./internal/codeindex/ | hard | b785acc | fail→pass |
| deny-paths-symlink | deny_paths can be bypassed through symlinks | ./internal/tools/ | hard | fe6b222 | fail→pass |
| global-hook-order | Global PreToolUse hooks judge the original input, not the rewritten one | ./internal/tools/ | medium | f170a8e | fail→pass |
| hook-ask-once-browser | User is asked twice for browser_open/browser_click when hook and domain policy both ask | ./internal/browser/ | hard | fd481e5 | fail→pass |
| inj-artifact-comments-redelivered | Artifact comments are delivered to the agent again and again | ./internal/artifact/ | medium | injected | fail→pass |
| inj-child-env-secret-suffix | Child processes inherit secret-looking environment variables | ./internal/config/ | hard | injected | fail→pass |
| inj-image-ageout-early | Attached images disappear from history one turn too early | ./internal/agent/ | medium | injected | fail→pass |
| inj-rrf-worst-first | Code search returns the least relevant results first | ./internal/codeindex/ | hard | injected | fail→pass |
| inj-subagent-turn-cap | Sub-agent calls exceed the per-turn cap by one | ./internal/agent/ | medium | injected | fail→pass |
| mz-latest-request-wins | Code graph loads pile up and stale responses overwrite the latest view | frontend/src/components/CodeGraphPanel.tsx + frontend/src/lib (latestRequest.check.ts) | medium | 5b94609 | fail→pass |
| mz-reranker-worst-first | Neural reranker promotes the least relevant results to the top | backend/app/services/reranker.py (app.test_reranker) | medium | injecte | fail→pass |
| print-json-model-text | JSON print output mangles ordinary model text | ./cmd/kode/ | medium | d1f99f2 | fail→pass |
| remotesync-ensure-code-project | Code index uploads have no provisioned project row on the server | ./internal/memory/remotesync/ | medium | c973df9 | fail→pass |
| secret-env-plan-restore | Exported API keys sit in kode's exec-time process environment | ./internal/config/ | hard | 0175fdb | fail→pass |

## Running

```sh
cd ~/workspace/harness-eval/eval
python3 run.py --mock auto-glob-no-match
python3 run.py --all
python3 run.py --heldout --all
python3 run.py --agent-cmd 'kode -p {ticket}' --timeout 900 <slug>...
```

Runner copies task to temp, runs agent in repo copy, enforces timeout, grades,
appends JSON line to results.jsonl. Mock test 2026-12-18: 0/2 as expected.

### Paired A/B of two kode builds (ab.py)

```sh
# Rebuild repo/ for the tasks (checks each fails in its buggy state, warms the Go cache)
python3 eval/rebuild_tasks.py --src ~/GolandProjects/kode <slug>...

# Dry run against the mock model first (free)
MOCK_MODE=loop python3 eval/mock_model.py &
KODE_ENDPOINT=http://127.0.0.1:8792/v1 KODE_MODEL=mock-1 KODE_API_KEY=x \
  python3 eval/ab.py --arm A= --bin A=bin/kode-before --arm B= --bin B=bin/kode-after \
  --common "--max-steps 25 --permission-mode auto" --rounds 1 --out runs/dry

# Unit tests
python3 -m unittest eval.test_ab
```

Arms differ by kode binary (builds of the commits before and after a harness
change), by extra flags, or both. Each round queues the two arms of a task
together in alternating order, real tasks first, so a run cut short by
`--budget-min` still yields paired data. `<out>/results.jsonl` holds one record
per job, and `<out>/report.md` is rewritten after every job. Held-out tasks are
refused. The process this serves is described in PROTOCOL.md.

## Environment

- Go tasks: Go at `~/workspace/.kode-try/go/bin/go` (go1.27.5),
  TMPDIR=~/workspace/.kode-try/tmp, GOCACHE=~/workspace/harness-eval/.gocache.
- memory-zone Python tasks: venv `~/workspace/harness-eval/.mz-venv`
  (Python 3.12, requirements installed ~4min, 276MB). Grade runtime ~7-37s.
  On RunPod recreate venv at same $HOME path.
- mz-latest-request-wins: node >=22.6 (check.ts standalone, ~1s).
- Adjust grade.sh paths if the pod layout differs.

## Known pre-existing failures (not graded by any task)

- kode internal/tools: TestCheckpointMultiTurnEditAndCreatedFileRewind
  (mode 0750 vs 0755, umask-like) fails at HEAD on this machine.
- memory-zone app.test_hooks fails at HEAD (AssertionError test_hooks.py:67).
- memory-zone test_code_neo4j needs real Neo4j, self-skips offline;
  17/18 backend suites pass offline, frontend checks 7/7.

## Dropped candidates

- kode bdc6be8, 610302f: no deterministic fail→pass test (behaviorally
  equivalent / race-window only). 75140a2, 10fb945: test-only, parent already
  correct. UI/rendering and remotesync wall-clock fixes avoided.
- memory-zone 5b7043d: frontend, no test. d051095 graph/neo4j parts: fake
  pattern-matches new Cypher text (would grade query shape) / needs Neo4j.
- Injected attempts not caught by target tests were replaced; 3 extra verified
  mutations left out at cap (see report-injected.md).

Detail reports: report-kode-split.md, report-memory-zone.md, report-injected.md.
