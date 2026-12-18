# Code index upload sends oversized batches and fails silently

Syncing the code index to a Memory Zone server sends upload batches that are too large: the server embeds a whole batch before answering, so a big batch times out, is retried unchanged, and no code ever gets indexed, with no visible warning. Upload batches must be bounded (by file count and total chunks/bytes), the project must be provisioned before uploading, a batch the server already committed must not be resent after a timeout, and persistent upload failures must surface a warning naming the cause.

Fix the bug in this repository. Run the relevant tests to check your work.
