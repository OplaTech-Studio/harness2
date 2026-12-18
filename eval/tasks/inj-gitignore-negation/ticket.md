# File listing inverts .gitignore rules

The project file listing gets .gitignore handling backwards: files matched by a plain ignore pattern (such as *.log) show up in the listing, while a file explicitly re-included with a negation pattern (such as !keep.log) is missing. Ignored files should be excluded and negated patterns should bring files back.

Fix the bug in this repository. Run the relevant tests to check your work.
