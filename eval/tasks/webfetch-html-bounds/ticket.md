# web_fetch HTML conversion can blow up on deeply nested pages

Fetching a web page with deeply nested HTML makes the HTML-to-markdown conversion produce unbounded output and ignore cancellation, hanging or exhausting memory. Conversion should be bounded, respect context cancellation, and error response bodies should be treated as untrusted content.

Fix the bug in this repository. Run the relevant tests to check your work.
