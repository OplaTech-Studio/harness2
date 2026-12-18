# Checkpoint size cap evicts the newest turn snapshots instead of the oldest

When a session's checkpoint snapshots exceed the size cap, the snapshots that get evicted are the most recent turns, while the oldest turns stay restorable. Eviction should sacrifice the oldest turn snapshots first and keep the newest ones available for rewind.

Fix the bug in this repository. Run the relevant tests to check your work.
