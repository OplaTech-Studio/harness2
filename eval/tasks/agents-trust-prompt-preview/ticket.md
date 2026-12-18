# Project sub-agents trust dialog does not show the agent prompts being trusted

Trusting project sub-agents asks the user to approve agents defined in the repository, but the trust prompt only carries each agent's one-line summary; the actual prompt body the agent will be told is never shown, so a malicious or surprising instruction in the body is approved unseen. The trust prompt must carry each project agent's prompt body so the dialog can preview it.

Fix the bug in this repository. Run the relevant tests to check your work.
