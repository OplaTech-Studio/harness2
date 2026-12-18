# User is asked twice for one web_fetch when both hook and domain policy ask

When a PreToolUse hook asks for confirmation and the tool's own domain policy also asks, the user gets two separate confirmation dialogs for a single web_fetch call. The hook ask and the policy ask for one tool call should share a single dialog.

Fix the bug in this repository. Run the relevant tests to check your work.
