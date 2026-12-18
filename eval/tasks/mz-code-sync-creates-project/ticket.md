# Code-only repositories never appear in the dashboard project list

A repository that is only ever synced through the code index (/code/sync or /code/index-files) and never through memory ingestion does not show up as a selectable project in the dashboard, even though its files are indexed. The first sync that actually stores a file should make the repository selectable as a project (named after its repo key, the only name the sync carries). Syncing a repository that already exists as a project must not rename it, and a sync that only deletes files must not create a project.

Fix the bug in this repository. Run the relevant tests to check your work.
