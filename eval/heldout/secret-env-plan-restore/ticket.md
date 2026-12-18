# Exported API keys sit in kode's exec-time process environment

API keys exported in the user's shell remain in kode's exec-time environment block, which other processes of the same user can read back (/proc/<pid>/environ on Linux, kern.procargs2 on macOS), including commands kode itself runs. Kode needs a startup step that plans which variables are secret (the same ones hidden from child processes, including provider api_key_env names from config), removes exactly those from the environment it re-executes with, hands them over out-of-band, and restores them into the live environment afterwards, rejecting malformed hand-over payloads and never re-doing the move in the already re-executed process.

Fix the bug in this repository. Run the relevant tests to check your work.
