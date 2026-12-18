# Code index uploads have no provisioned project row on the server

Memory sync provisions its project row on the kode server before pushing, but the code index upload path has no equivalent: the workspace's code project is never created (or is created inconsistently), so the server does not list the checkout before any memory sync ran. There should be a way to provision the code index project with the same id and name memory sync uses, once per key per session and shared with memory sync so only one POST goes out, only after trust and code-upload consent are already in place and without prompting; an "already exists" (409) answer counts as provisioned and an existing project keeps its name.

Fix the bug in this repository. Run the relevant tests to check your work.
