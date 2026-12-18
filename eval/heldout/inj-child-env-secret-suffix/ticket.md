# Child processes inherit secret-looking environment variables

Environment variables whose names look like credentials (for example names ending in _TOKEN or _KEY) are supposed to be stripped from the environment handed to child processes. Instead they are passed through, so a spawned command can read them.

Fix the bug in this repository. Run the relevant tests to check your work.
