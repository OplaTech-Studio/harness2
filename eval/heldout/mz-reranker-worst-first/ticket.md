# Neural reranker promotes the least relevant results to the top

With a neural reranker model configured (one that returns negative logit scores, where a less-negative score means more relevant), code search and memory fact ordering come back roughly worst-first: the result the reranker scored highest sinks, and clearly irrelevant results are promoted above the matching definition. Without a reranker model configured, ordering looks correct. Reranked ordering must follow the reranker's relevance scores.

Fix the bug in this repository. Run the relevant tests to check your work.
