---
name: self-healing-diagnostic-loop
description: Continuous self-healing diagnostic and verification feedback loop for TRKPTVPLAYER. Use this skill whenever an error occurs during building, syncing, or running installation scripts (such as parsing `kurulum_log.txt`). The agent must analyze the error, apply a targeted fix using project tools, and verify resolution through subsequent test runs or log checks.
---

# Self-Healing Diagnostic & Verification Feedback Loop

## Core Protocol
When any error, build failure, sync warning, or installation log error (`kurulum_log.txt`) is reported:
1. **Diagnostic & Analysis:** Read the error message or log output thoroughly to identify the precise root cause (e.g., missing dependencies, working directory path mismatch, permission denial, or missing build files).
2. **Targeted Fix Implementation:** Apply precise code or script modifications using built-in editing tools (`replace_file_content`, `write_file`). Never use shell-based destructive file edits.
3. **Verification & Re-Check:** Re-run builds, compilation (`csc.exe`), or instruct the user to test and verify the output. Inspect the resulting logs (`kurulum_log.txt`) to confirm whether the issue is fully resolved.
4. **Iterative Refinement:** If the error persists, analyze the new log output and repeat the loop until 100% success is achieved.
