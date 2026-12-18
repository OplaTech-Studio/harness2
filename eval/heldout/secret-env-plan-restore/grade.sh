#!/bin/sh
# Grade: relevant package tests only. Exit 0 = pass.
cd "$(dirname "$0")/repo" || exit 2
export TMPDIR="$HOME/workspace/.kode-try/tmp"
export GOCACHE="$HOME/workspace/harness-eval/.gocache"
mkdir -p "$TMPDIR" "$GOCACHE"
exec "$HOME/workspace/.kode-try/go/bin/go" test ./internal/config/ -run 'TestPlanSecretEnvMovesWhatChildEnvHides|TestPlanSecretEnvHasNothingToDo|TestTakeSecretsFD|TestRestoredSecretsBehaveLikeExportedOnes|TestRestoreSecretEnvRejectsMalformedPayload' -count=1 -timeout 300s
