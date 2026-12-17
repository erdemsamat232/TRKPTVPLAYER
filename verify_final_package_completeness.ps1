$pkg = "$([Environment]::GetFolderPath('Desktop'))\TRKPTVPLAYER_Final_Paket"
$internal = "$pkg\_internal"

$report = @()

if (Test-Path "$pkg\index.html") {
    $html = Get-Content "$pkg\index.html" -Raw
    $hasBtn = $html.Contains("syncGithubBtn")
    $hasBadge = $html.Contains("v2.2")
    $report += "index.html in root: EXISTS (GithubBtn: $hasBtn, Badge: $hasBadge)"
} else { $report += "index.html in root: MISSING" }

if (Test-Path "$internal\index.html") {
    $html = Get-Content "$internal\index.html" -Raw
    $hasBtn = $html.Contains("syncGithubBtn")
    $hasBadge = $html.Contains("v2.2")
    $report += "index.html in _internal: EXISTS (GithubBtn: $hasBtn, Badge: $hasBadge)"
} else { $report += "index.html in _internal: MISSING" }

if (Test-Path "$internal\turk_iptv_desktop.py") {
    $py = Get-Content "$internal\turk_iptv_desktop.py" -Raw
    $hasApi = $py.Contains("force_github_sync")
    $report += "turk_iptv_desktop.py in _internal: EXISTS (force_github_sync API: $hasApi)"
} else { $report += "turk_iptv_desktop.py in _internal: MISSING" }

if (Test-Path "$internal\iptv_core.py") {
    $core = Get-Content "$internal\iptv_core.py" -Raw
    $hasFallback = $core.Contains("BUILTIN_FALLBACK_M3U")
    $report += "iptv_core.py in _internal: EXISTS (Builtin Fallback: $hasFallback)"
} else { $report += "iptv_core.py in _internal: MISSING" }

if (Test-Path "$pkg\TurkIPTV_Desktop.exe") {
    $report += "TurkIPTV_Desktop.exe launcher: EXISTS"
} else { $report += "TurkIPTV_Desktop.exe launcher: MISSING" }

if (Test-Path "$internal\bin\ffmpeg.exe") {
    $report += "FFmpeg binary in _internal/bin: EXISTS"
} else { $report += "FFmpeg binary in _internal/bin: MISSING" }

if (Test-Path "$pkg\installed_accepted.json") {
    $report += "installed_accepted.json: EXISTS"
} else { $report += "installed_accepted.json: MISSING" }

$report | Out-String
