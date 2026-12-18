# Sub-agent calls exceed the per-turn cap by one

Sub-agent calls are capped per turn, but a turn that keeps requesting sub-agents ends up running one more than the cap allows (25 runs against a cap of 24). Once the per-turn budget is exhausted, further sub-agent calls in that turn must be refused.

Fix the bug in this repository. Run the relevant tests to check your work.
