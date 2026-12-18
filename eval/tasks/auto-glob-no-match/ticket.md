# Auto mode silently allows shell commands with unmatched path globs

In auto permission mode, a shell command that references a path glob which does not match anything yet (for example writing to a new file pattern that does not exist) is allowed without asking. Because the glob matches nothing, the command can create or modify files outside the paths auto mode is supposed to permit. Auto mode should ask for confirmation when a path glob in a shell command matches nothing yet.

Fix the bug in this repository. Run the relevant tests to check your work.
