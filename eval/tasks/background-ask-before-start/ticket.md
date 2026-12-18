# Background processes and hook asks can bypass the confirmation dialog

In auto mode a background shell process can start without a confirmation dialog, and a PreToolUse hook that asks for confirmation can end up effectively allowing the tool call. Background starts and hook asks must stay behind a dialog: an ask must never silently become an allow.

Fix the bug in this repository. Run the relevant tests to check your work.
