# User is asked twice for browser_open/browser_click when hook and domain policy both ask

When a PreToolUse hook asks for confirmation and the browser domain policy also asks, browser_open and browser_click show a generic confirmation followed by a second domain dialog for one call; when only the hook asks, its reason is not shown in the domain dialog. One dialog should name both reasons and one answer should cover both, only the policy part may be persisted ("don't ask again"), a dialog carrying a hook ask must not be approved unseen by a policy re-check, browser tools without a dialog of their own keep the generic confirmation, and headless sessions refuse.

Fix the bug in this repository. Run the relevant tests to check your work.
