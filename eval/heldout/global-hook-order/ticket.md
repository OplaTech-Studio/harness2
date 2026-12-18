# Global PreToolUse hooks judge the original input, not the rewritten one

When a project PreToolUse hook rewrites a tool call's arguments, global PreToolUse hooks still see and judge the original arguments, so a rewrite can smuggle input past global policy. Global hooks must run last, on the final rewritten arguments, and the tool-done event should show the rewritten arguments.

Fix the bug in this repository. Run the relevant tests to check your work.
