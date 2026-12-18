# web_fetch HTTP error bodies are shown as trusted text

When web_fetch gets an HTTP error status, the preview of the response body is inlined into the tool result as plain trusted text. A hostile server can put prompt-injection text (including a fake closing untrusted-content tag) in its error body and have it presented to the model unwrapped. Error body previews must be wrapped as untrusted web content, with any embedded closing tag neutralized so the body cannot break out of the wrapper.

Fix the bug in this repository. Run the relevant tests to check your work.
