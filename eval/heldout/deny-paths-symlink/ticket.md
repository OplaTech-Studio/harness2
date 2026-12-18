# deny_paths can be bypassed through symlinks

A symlink inside the workspace that points to a path listed in deny_paths can still be read through read_file and @ mentions, bypassing the deny rule. Checkpoint restore can also follow symlinked parent directories. Deny rules must apply to the resolved symlink target, and restore must refuse symlinked parents.

Fix the bug in this repository. Run the relevant tests to check your work.
