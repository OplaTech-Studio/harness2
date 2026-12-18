# JSON print output mangles ordinary model text

When kode runs in print mode with --output-format json or stream-json, ordinary model reply text is being altered/redacted even when it contains no secrets, while real API keys must still be redacted. Structured output should keep normal model text intact and only redact actual credential material.

Fix the bug in this repository. Run the relevant tests to check your work.
