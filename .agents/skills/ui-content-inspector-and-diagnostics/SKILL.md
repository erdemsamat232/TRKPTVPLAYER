---
name: ui-content-inspector-and-diagnostics
description: Persistent UI Content Inspector and Automated Diagnostics Skill for TRKPTVPLAYER and future projects. Use this skill to inspect active UI windows, detect empty interfaces or missing visual elements, capture dialog text and error popups via Win32 automation, and guide self-healing repairs until the UI is fully rendered and operational.
---

# UI Content Inspector & Automated Diagnostics Protocol

## Overview
This skill establishes an automated UI inspection, visual content analysis, and error reporting mechanism across all current and future project tasks. It bridges code-level changes with actual screen rendering.

## Core Operational Rules

### 1. UI Content & Visual Inspection
- **Active Window Inspection:** Before declaring any feature or UI complete, inspect the running application's visible window title and UI element hierarchy using Win32 API (`EnumWindows`, `GetWindowText`, `EnumChildWindows`).
- **Empty State Detection:** Check if the rendered interface is displaying an empty state (e.g. `Henüz liste yok`, blank splash overlays, unrendered tiles, white/unstyled fallbacks, or missing channel lists).
- **DOM & Data Integrity Verification:** Inspect the frontend data pipeline (`get_app_data`, `S.lists`, `library.json`, `index.html`) to ensure backend data matches frontend DOM rendering.

### 2. Error Notification & Exception Relaying
- **Popup & Dialog Capture:** Automatically capture and parse error dialog titles and message bodies (e.g., PyInstaller `Unhandled exception in script`, `ImportError`, `Komut Dizisi Hatası`, script timeouts).
- **Log Relaying:** Continuously monitor `kurulum_log.txt` and `app_error.log` to capture any background exceptions.

### 3. Automated Repair & Verification Loop
- **Deficiency Fixes:** When an empty screen or error popup is detected, immediately formulate targeted fixes (e.g., auto-hiding splash screens, seeding `default_playlist.m3u`, populating `lists` in `library.json`, or setting `ScriptErrorsSuppressed = true`).
- **Re-Verification:** Re-inspect the UI window after applying fixes to confirm that:
  - The window is open and focused in the foreground.
  - Channels, groups, and UI tiles are actively rendered.
  - No error popups or blank screens remain.
