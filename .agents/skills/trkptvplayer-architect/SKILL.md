---
name: trkptvplayer-architect
description: Project architecture tracker and design system guide for TRKPTVPLAYER. Use this skill to maintain continuity across AI sessions, track project structure (Jetpack Compose, Media3 IPTV playback, M3U auto-updater workflow), manage Gradle 9.9.4 configuration, oversee native C# bootstrap installation and logging, and enforce self-healing UI content inspection.
---

# TRKPTVPLAYER Project Architect & State Tracker

## Overview
TRKPTVPLAYER is an advanced Android IPTV player and automated desktop/mobile ecosystem integrating Jetpack Compose, ExoPlayer/Media3, automated M3U playlist/EPG GitHub Actions sync, and native Windows C# bootstrap installation (`TRKPTVPLAYER_Kurulum.exe`).

## Core Architecture & Components
1. **Android App Module (`app/`):**
   - Built with Jetpack Compose & Material 3.
   - Gradle 9.9.4 build configuration (`settings.gradle.kts`, root & app `build.gradle.kts`).
2. **Online Bootstrap Installer (`TRKPTVPLAYER_Kurulum.exe` / `install_online.ps1`):**
   - Native C# launcher (`install_launcher.cs` compiled via `csc.exe`).
   - Requests UAC Administrator privileges automatically (`runas`).
   - Downloads the latest repository release/master zip from GitHub (`erdemsamat232/TRKPTVPLAYER`), extracts it, and installs to `C:\Program Files\TRKPTVPLAYER`.
   - Built-in PowerShell transcript logging (`kurulum_log.txt` on Desktop) for remote debugging without screen access.
3. **Automation & Playlists:**
   - GitHub Actions (`update-iptv.yml`) automatically refreshes live `.m3u8` streams and EPG guides every 6 hours via `yt-dlp`.

## AI Operational Rules & Skills Integration
- **Linked Skills:** `self-healing-diagnostic-loop` & `ui-content-inspector-and-diagnostics`.
- **UI Content Inspection:** Continuously inspect active windows, empty UI states, missing channel lists, and popup errors.
- **In-Place Minimalist Updates:** Never create arbitrary extra files unless explicitly requested with a specific path.
- **Verification:** Re-verify UI rendering and log output after every fix.
