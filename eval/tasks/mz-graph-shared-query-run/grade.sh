#!/bin/sh
# Grade: relevant self-check only. Exit 0 = pass.
cd "$(dirname "$0")/repo" || exit 2
cd backend && exec "$HOME/workspace/harness-eval/.mz-venv/bin/python" -m app.test_code_graph
