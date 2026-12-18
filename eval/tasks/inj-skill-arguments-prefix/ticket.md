# Skill argument substitution also rewrites $ARGUMENTS_DIR and similar names

Invoking a skill substitutes the arguments into the skill body, but it also mangles longer placeholder-like names: a body containing "$ARGUMENTS_DIR" comes out with the arguments spliced into the front of that name (for example "x_DIR" when invoked with "x"). Only the standalone $ARGUMENTS placeholder should be replaced.

Fix the bug in this repository. Run the relevant tests to check your work.
