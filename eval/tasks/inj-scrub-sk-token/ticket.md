# OpenAI-style sk- keys are not redacted from text sent to the memory server

Text bound for the memory server is supposed to have credentials redacted before it leaves the machine. Other credential shapes are caught, but an OpenAI-style key (sk- followed by a long token) passes through in plain text.

Fix the bug in this repository. Run the relevant tests to check your work.
