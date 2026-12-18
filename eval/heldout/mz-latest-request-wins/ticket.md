# Code graph loads pile up and stale responses overwrite the latest view

In the dashboard code graph panel, every mode switch, path filter change and node click starts a new graph/inspect request without cancelling the previous one. Slow loads invite more clicks, the requests pile up, and whichever response arrives last wins — not the one the user asked for last — so the panel can end up showing a mode or node the user already moved away from. Closing the inspector while its request is pending can also reopen it when the response lands. A newer request must supersede (abort) the one before it, results that resolve after being superseded must be dropped, leaving the panel must cancel pending requests, and an aborted request must not be shown as an error.

Fix the bug in this repository. Run the relevant tests to check your work.
