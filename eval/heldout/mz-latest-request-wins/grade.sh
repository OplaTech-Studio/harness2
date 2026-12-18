#!/bin/sh
# Grade: relevant self-check only. Exit 0 = pass.
cd "$(dirname "$0")/repo" || exit 2
cd frontend && exec node --experimental-strip-types src/lib/latestRequest.check.ts
