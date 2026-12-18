# Hook timeouts above 10 minutes are accepted in config

A lifecycle or post_edit hook configured with a timeout far above 10 minutes (for example "11m" or "1h") loads without complaint, so a repository can make a hook hold a tool call or the turn for as long as it likes. Config loading should reject hook timeouts above 10 minutes.

Fix the bug in this repository. Run the relevant tests to check your work.
