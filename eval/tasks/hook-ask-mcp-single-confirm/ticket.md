# Hook ask on an MCP tool opens a second confirmation dialog

When a PreToolUse hook answers "ask" for an MCP tool call that policy otherwise allows, the user is confirmed once generically and then shown a second MCP-tool dialog for the same call (and that second dialog can be approved by a policy re-check without being seen). A hook ask on an MCP tool should be confirmed exactly once, a headless session should refuse it, and project hooks should run before global hooks.

Fix the bug in this repository. Run the relevant tests to check your work.
