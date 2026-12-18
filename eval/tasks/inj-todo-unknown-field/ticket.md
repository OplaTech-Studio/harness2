# todo_write silently accepts unknown argument fields

A todo_write call whose arguments contain an unknown extra field is accepted and applied (for example, an empty items list plus a stray field clears the todo list) instead of being rejected as invalid. Malformed todo_write arguments must be refused without changing the existing list.

Fix the bug in this repository. Run the relevant tests to check your work.
