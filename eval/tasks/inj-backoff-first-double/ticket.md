# Remote sync retry delay starts at twice the intended base

After the first failed remote sync, the wait before retrying is twice the configured base delay, and every subsequent wait is likewise one doubling ahead of where it should be (2x, 4x, 8x the base instead of 1x, 2x, 4x). The first retry should wait one base delay, doubling per consecutive failure up to the cap.

Fix the bug in this repository. Run the relevant tests to check your work.
