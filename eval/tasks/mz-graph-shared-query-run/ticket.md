# Concurrent identical code-graph requests each run the full query set

Loading the code graph for a large checkout takes seconds of database time. When several identical graph requests overlap (same checkout, mode, path prefix and limit) — for example a dashboard user switching modes back and forth, or a client retrying after giving up — each copy runs the full query set and they slow each other down. Concurrent identical requests should share a single run of the queries. Different requests must still run their own queries, a finished run must not be served from a cache to later requests, one caller disconnecting or giving up must not cancel the run the others are waiting on, and if the shared run fails every waiter must see the error.

Fix the bug in this repository. Run the relevant tests to check your work.
