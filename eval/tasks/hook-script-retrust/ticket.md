# Editing a trusted project hook script does not require re-trust

After a project hook is trusted, editing the hook script lets the new script content run under the old trust decision. Project hook trust must be keyed to the script content so an edited script requires trusting again. Hook timeouts should also be capped.

Fix the bug in this repository. Run the relevant tests to check your work.
