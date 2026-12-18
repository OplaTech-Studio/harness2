# /code/sync batches time out embedding chunks one batch at a time

Syncing a 50-file batch of a real repository takes one to two minutes and hits the client request timeout, even though the server eventually commits it. Most of that time is spent embedding the batch's chunks: roughly a thousand chunks make 16-30 embedding calls, and they are made strictly one after another. Embedding calls for one sync should run with bounded concurrency (configurable, defaulting to a small number in flight — neither one at a time nor all at once), without changing which chunks get embedded or the sync result.

Fix the bug in this repository. Run the relevant tests to check your work.
