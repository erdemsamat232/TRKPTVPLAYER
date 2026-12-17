if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

$desktopPkg = "$([Environment]::GetFolderPath('Desktop'))\TRKPTVPLAYER_Guncel_Paket"
if (-not (Test-Path $desktopPkg)) {
    New-Item -ItemType Directory -Path $desktopPkg -Force
}

Copy-Item "turk_iptv_desktop.py" "$desktopPkg\turk_iptv_desktop.py" -Force
Copy-Item "iptv_core.py" "$desktopPkg\iptv_core.py" -Force
Copy-Item "iptv_legal.py" "$desktopPkg\iptv_legal.py" -Force
Copy-Item "iptv_updater.py" "$desktopPkg\iptv_updater.py" -Force
if (Test-Path "iptv_repair.py") { Copy-Item "iptv_repair.py" "$desktopPkg\iptv_repair.py" -Force }
if (Test-Path "iptv_transcode.py") { Copy-Item "iptv_transcode.py" "$desktopPkg\iptv_transcode.py" -Force }
Copy-Item "index.html" "$desktopPkg\index.html" -Force

if (Test-Path "ozel-kanallar.m3u") {
    Copy-Item "ozel-kanallar.m3u" "$desktopPkg\default_playlist.m3u" -Force
}

foreach ($folder in @("assets", "vendor", "webview")) {
    $src = "TurkIPTV_Desktop_Tasinabilir\_internal\$folder"
    if (Test-Path $src) {
        Copy-Item $src "$desktopPkg\$folder" -Recurse -Force
    }
}

$batContent = @"
@echo off
cd /d "%~dp0"
pythonw.exe turk_iptv_desktop.py
"@
Set-Content -Path "$desktopPkg\Baslat.bat" -Value $batContent -Encoding UTF8

$sh = New-Object -ComObject WScript.Shell
$sc = $sh.CreateShortcut("$desktopPkg\..\TRKPTVPLAYER.lnk")
$sc.TargetPath = "$desktopPkg\Baslat.bat"
$sc.WorkingDirectory = $desktopPkg
if (Test-Path "$desktopPkg\icon.ico") {
    $sc.IconLocation = "$desktopPkg\icon.ico,0"
}
$sc.Save()

Write-Host "Flat package deployed successfully!" -ForegroundColor Green
