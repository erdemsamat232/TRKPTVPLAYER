# Türk IPTV Desktop — Windows distribution

This public repository contains the Windows application package, update metadata, and public EPG data. It does not publish the project source tree.

- Download page: [Windows application](./Windows/)
- Keep `TurkIPTV_Desktop.exe` and its `_internal` folder together.
- Privacy and data-use notice: [read the notice](./Windows/_internal/GIZLILIK_BILDIRIMI.md)
- If FFmpeg is unavailable, the app downloads a pinned LGPL build on startup and verifies its SHA-256 before installation. Details: [FFmpeg notice](./Windows/FFMPEG_NOTICE.txt).

The application checks the public `Windows/_internal/version.json` file and downloads updates from this repository. Do not remove or rename those paths.

Some runtime files, including the user-interface resource, must be distributed with the app and can be inspected. A desktop app cannot keep client-side data or embedded credentials secret; do not put API keys or passwords in it.
