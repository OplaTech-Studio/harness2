# Browser fetch handlers starting during a wait misuse the wait counter

While browser_open or browser_click waits for the fetch handlers it already started, a new Fetch.requestPaused event can start another handler. Counting in-flight handlers with a sync.WaitGroup makes that an Add-from-zero concurrent with Wait, which the race detector flags and which can return from the wait while a handler is still in flight. The in-flight fetch count must allow handlers to start while a tool call is already waiting, and the wait must return only once every handler is done. No real Chrome is needed to reproduce this.

Fix the bug in this repository. Run the relevant tests to check your work.
