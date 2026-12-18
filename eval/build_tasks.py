#!/usr/bin/env python3
import subprocess, os, json, shutil, sys
ROOT=os.path.expanduser('~/workspace/harness-eval')
SRC=f'{ROOT}/kode-src'
GO=os.path.expanduser('~/workspace/.kode-try/go/bin/go')
ENV={**os.environ,'TMPDIR':os.path.expanduser('~/workspace/.kode-try/tmp'),'GOCACHE':f'{ROOT}/.gocache','GOFLAGS':'-mod=mod','CGO_ENABLED':'1'}
CANDS=[
 # slug, commit, pkg, test regex, difficulty, ticket title, ticket body
 ('auto-glob-no-match','a31e75e','./internal/agent/','TestShellAutoModeAsksForAGlobThatMatchesNothingYet','easy',
  'Auto mode silently allows shell commands with unmatched path globs',
  'In auto permission mode, a shell command that references a path glob which does not match anything yet (for example writing to a new file pattern that does not exist) is allowed without asking. Because the glob matches nothing, the command can create or modify files outside the paths auto mode is supposed to permit. Auto mode should ask for confirmation when a path glob in a shell command matches nothing yet.'),
 ('print-json-model-text','d1f99f2','./cmd/kode/','TestStructuredPrintKeepsOrdinaryModelTextAndRedactsRealKeys','medium',
  'JSON print output mangles ordinary model text',
  'When kode runs in print mode with --output-format json or stream-json, ordinary model reply text is being altered/redacted even when it contains no secrets, while real API keys must still be redacted. Structured output should keep normal model text intact and only redact actual credential material.'),
 ('webfetch-html-bounds','396945c','./internal/tools/','TestHTMLToMarkdownBoundsDeepNestingOutputAndCancellation','medium',
  'web_fetch HTML conversion can blow up on deeply nested pages',
  'Fetching a web page with deeply nested HTML makes the HTML-to-markdown conversion produce unbounded output and ignore cancellation, hanging or exhausting memory. Conversion should be bounded, respect context cancellation, and error response bodies should be treated as untrusted content.'),
 ('read-waits-for-hook-rewrite','fc524f2','./internal/tools/','TestReadFileWaitsForInPlaceHookRewrite','hard',
  'File reads race with hook rewrites of the same path',
  'When a hook rewrites a file in place while the agent reads the same path, the read can observe stale or partially rewritten content. Reads of a path must be serialized with edits and hook rewrites of that same path so a read never races an in-flight rewrite.'),
 ('deny-paths-symlink','fe6b222','./internal/tools/','TestRedTeamSymlinkToDeniedPathRefusedByReadFileAndMentions|TestOpenRestoreParentRefusesSymlinkedParents','hard',
  'deny_paths can be bypassed through symlinks',
  'A symlink inside the workspace that points to a path listed in deny_paths can still be read through read_file and @ mentions, bypassing the deny rule. Checkpoint restore can also follow symlinked parent directories. Deny rules must apply to the resolved symlink target, and restore must refuse symlinked parents.'),
 ('init-ask-before-replace','408c3dc','./internal/tools/','TestAskBeforeReplacingProtectsTheFileByIdentityUntilReleased','medium',
  '/init can replace the root AGENTS.md without asking',
  'Running /init can replace the existing root AGENTS.md without asking for confirmation, including in accept-edits style modes. Before an /init turn replaces the root AGENTS.md, kode must ask, in every permission mode, and the protection must hold for that file until it is released.'),
 ('codeindex-upload-batches','b785acc','./internal/codeindex/','TestChunkCapSplitsUploadBatches|TestUploadEnsuresTheProjectFirst','hard',
  'Code index upload sends oversized batches and fails silently',
  'Syncing the code index to a Memory Zone server sends upload batches that are too large: the server embeds a whole batch before answering, so a big batch times out, is retried unchanged, and no code ever gets indexed, with no visible warning. Upload batches must be bounded (by file count and total chunks/bytes), the project must be provisioned before uploading, a batch the server already committed must not be resent after a timeout, and persistent upload failures must surface a warning naming the cause.'),
 ('hook-script-retrust','29c8fe7','./internal/tools/','TestRedTeamEditedProjectHookScriptRequiresRetrust','hard',
  'Editing a trusted project hook script does not require re-trust',
  'After a project hook is trusted, editing the hook script lets the new script content run under the old trust decision. Project hook trust must be keyed to the script content so an edited script requires trusting again. Hook timeouts should also be capped.'),
 ('background-ask-before-start','0364051','./internal/tools/','TestBackgroundAutoModeAsksBeforeStartingAProcess|TestRedTeamPreToolUseAskNeverBecomesAllow','medium',
  'Background processes and hook asks can bypass the confirmation dialog',
  'In auto mode a background shell process can start without a confirmation dialog, and a PreToolUse hook that asks for confirmation can end up effectively allowing the tool call. Background starts and hook asks must stay behind a dialog: an ask must never silently become an allow.'),
 ('global-hook-order','f170a8e','./internal/tools/','TestRedTeamGlobalPreToolUseHookJudgesProjectRewrittenInput','medium',
  'Global PreToolUse hooks judge the original input, not the rewritten one',
  'When a project PreToolUse hook rewrites a tool call\'s arguments, global PreToolUse hooks still see and judge the original arguments, so a rewrite can smuggle input past global policy. Global hooks must run last, on the final rewritten arguments, and the tool-done event should show the rewritten arguments.'),
 ('hook-ask-once-webfetch','fd481e5','./internal/tools/','TestWebFetchHookAskSharesOneDialogWithDomainPolicy','medium',
  'User is asked twice for one web_fetch when both hook and domain policy ask',
  'When a PreToolUse hook asks for confirmation and the tool\'s own domain policy also asks, the user gets two separate confirmation dialogs for a single web_fetch call. The hook ask and the policy ask for one tool call should share a single dialog.'),
]
def sh(cmd,cwd=None,timeout=900):
    r=subprocess.run(cmd,cwd=cwd,env=ENV,capture_output=True,text=True,timeout=timeout)
    return r
results={}
for slug,commit,pkg,pat,diff,title,body in CANDS:
    parent=sh(['git','rev-parse',commit+'^'],cwd=SRC).stdout.strip()
    full=sh(['git','rev-parse',commit],cwd=SRC).stdout.strip()
    tdir=f'{ROOT}/eval/tasks/{slug}'
    if os.path.exists(tdir): shutil.rmtree(tdir)
    os.makedirs(f'{tdir}/repo')
    # archive parent
    p=subprocess.run(['git','archive',parent],cwd=SRC,capture_output=True,env=ENV)
    subprocess.run(['tar','-x','-C',f'{tdir}/repo'],input=p.stdout,check=True)
    # overlay test files from fix commit
    files=sh(['git','diff','--name-only',parent,full],cwd=SRC).stdout.split()
    testfiles=[f for f in files if f.endswith('_test.go')]
    for f in testfiles:
        content=subprocess.run(['git','show',f'{full}:{f}'],cwd=SRC,capture_output=True,env=ENV).stdout
        dest=f'{tdir}/repo/{f}'; os.makedirs(os.path.dirname(dest),exist_ok=True)
        open(dest,'wb').write(content)
    grade=f'''#!/bin/sh
# Grade: relevant package tests only. Exit 0 = pass.
cd "$(dirname "$0")/repo" || exit 2
export TMPDIR="$HOME/workspace/.kode-try/tmp"
export GOCACHE="$HOME/workspace/harness-eval/.gocache"
mkdir -p "$TMPDIR" "$GOCACHE"
exec "$HOME/workspace/.kode-try/go/bin/go" test {pkg} -run '{pat}' -count=1 -timeout 300s
'''
    open(f'{tdir}/grade.sh','w').write(grade); os.chmod(f'{tdir}/grade.sh',0o755)
    open(f'{tdir}/ticket.md','w').write(f'# {title}\n\n{body}\n\nFix the bug in this repository. Run the relevant tests to check your work.\n')
    meta={'slug':slug,'source_commit':full,'parent_commit':parent,'package':pkg,'test_pattern':pat,'difficulty':diff,'title':title,'test_files_overlaid':testfiles}
    json.dump(meta,open(f'{tdir}/meta.json','w'),indent=2)
    # verify fail
    r=sh(['./grade.sh'],cwd=tdir)
    fail_ok = r.returncode!=0
    compile_err = 'build failed' in (r.stdout+r.stderr) or '[build failed]' in (r.stdout+r.stderr)
    print(f'{slug}: buggy grade exit={r.returncode} compile_err={compile_err}')
    if compile_err: print((r.stdout+r.stderr)[-1500:])
    # apply fix in temp copy
    tmp=f'{ROOT}/.verify-{slug}'
    if os.path.exists(tmp): shutil.rmtree(tmp)
    shutil.copytree(tdir,tmp)
    # overlay non-test files from fix (excluding docs)
    for f in files:
        if f.endswith('_test.go') or f.endswith('.md'): continue
        content=subprocess.run(['git','show',f'{full}:{f}'],cwd=SRC,capture_output=True,env=ENV)
        if content.returncode!=0: continue
        dest=f'{tmp}/repo/{f}'; os.makedirs(os.path.dirname(dest),exist_ok=True)
        open(dest,'wb').write(content.stdout)
    r2=sh(['./grade.sh'],cwd=tmp)
    print(f'{slug}: fixed grade exit={r2.returncode}')
    if r2.returncode!=0: print((r2.stdout+r2.stderr)[-1500:])
    shutil.rmtree(tmp)
    results[slug]={'fail_on_buggy':fail_ok,'compile_err_on_buggy':compile_err,'pass_with_fix':r2.returncode==0}
json.dump(results,open(f'{ROOT}/eval/verify-results.json','w'),indent=2)
print(json.dumps(results,indent=2))
