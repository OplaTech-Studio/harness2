# Edit status line reports added and removed line counts swapped

After editing a file, the status line summary of changed lines has the counts backwards: a pure insertion of one line is reported as "-1", a pure deletion as "+1", and an edit that adds 3 lines and removes 2 shows "+2 -3".

Fix the bug in this repository. Run the relevant tests to check your work.
