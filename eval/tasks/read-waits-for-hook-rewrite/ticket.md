# File reads race with hook rewrites of the same path

When a hook rewrites a file in place while the agent reads the same path, the read can observe stale or partially rewritten content. Reads of a path must be serialized with edits and hook rewrites of that same path so a read never races an in-flight rewrite.

Fix the bug in this repository. Run the relevant tests to check your work.
