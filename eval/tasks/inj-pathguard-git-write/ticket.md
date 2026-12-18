# Writes inside the worktree's .git directory are not blocked

The write guard is supposed to refuse writes into the worktree's git metadata, but a write to a path such as .git/config inside the workspace is allowed through. Writes under .git must be blocked even though they are inside the worktree.

Fix the bug in this repository. Run the relevant tests to check your work.
