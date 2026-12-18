# Shift+Tab mode cycling skips auto mode

Cycling the permission mode with Shift+Tab goes default -> acceptEdits -> plan -> default. Auto mode is never reached, so there is no way to cycle into it. The cycle should visit every mode in order: default, acceptEdits, auto, plan, then back to default.

Fix the bug in this repository. Run the relevant tests to check your work.
