# Context pruning removes tool results from the current turn

When context usage crosses the batch-prune threshold, bulky tool results from earlier turns are supposed to be pruned while everything from the current turn stays intact for the model. Instead, tool results produced in the current turn are also being pruned away, so the model loses output it has not finished using yet.

Fix the bug in this repository. Run the relevant tests to check your work.
