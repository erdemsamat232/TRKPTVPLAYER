if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

$desktop = [Environment]::GetFolderPath('Desktop')
$finalPkg = "$desktop\TRKPTVPLAYER_Final_Paket"
$internal = "$finalPkg\_internal"

if (-not (Test-Path $finalPkg)) { New-Item -ItemType Directory -Path $finalPkg -Force | Out-Null }
if (-not (Test-Path $internal)) { New-Item -ItemType Directory -Path $internal -Force | Out-Null }
if (-not (Test-Path "$internal\bin")) { New-Item -ItemType Directory -Path "$internal\bin" -Force | Out-Null }

if (Test-Path "TurkIPTV_Desktop.exe") {
    Copy-Item "TurkIPTV_Desktop.exe" "$finalPkg\TurkIPTV_Desktop.exe" -Force
}

if (Test-Path "index.html") {
    Copy-Item "index.html" "$finalPkg\index.html" -Force
    Copy-Item "index.html" "$internal\index.html" -Force
}

if (Test-Path "TurkIPTV_Desktop_Tasinabilir\_internal\turk_iptv_desktop.py") {
    Copy-Item "TurkIPTV_Desktop_Tasinabilir\_internal\turk_iptv_desktop.py" "$internal\turk_iptv_desktop.py" -Force
} elseif (Test-Path "turk_iptv_desktop.py") {
    Copy-Item "turk_iptv_desktop.py" "$internal\turk_iptv_desktop.py" -Force
}

Copy-Item "iptv_core.py" "$internal\iptv_core.py" -Force
Copy-Item "iptv_legal.py" "$internal\iptv_legal.py" -Force
Copy-Item "iptv_updater.py" "$internal\iptv_updater.py" -Force

$srcFfmpeg = "C:\Users\ERDEM EV\AppData\Local\Programs\Python\Python312\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
if (Test-Path $srcFfmpeg) {
    Copy-Item $srcFfmpeg "$internal\bin\ffmpeg.exe" -Force
}

if (Test-Path "ozel-kanallar.m3u") {
    Copy-Item "ozel-kanallar.m3u" "$internal\default_playlist.m3u" -Force
    Copy-Item "ozel-kanallar.m3u" "$finalPkg\default_playlist.m3u" -Force
}

$json = '{"disclaimer_accepted": true, "disclaimer_version": 1}'
Set-Content -Path "$finalPkg\installed_accepted.json" -Value $json -Force
Set-Content -Path "$internal\installed_accepted.json" -Value $json -Force

$sh = New-Object -ComObject WScript.Shell
$sc = $sh.CreateShortcut("$desktop\TRKPTVPLAYER.lnk")
$sc.TargetPath = "$finalPkg\TurkIPTV_Desktop.exe"
$sc.WorkingDirectory = $internal
if (Test-Path "$finalPkg\icon.ico") {
    $sc.IconLocation = "$finalPkg\icon.ico,0"
}
$sc.Save()

Write-Host "MASTER DEPLOYMENT COMPLETE TO TRKPTVPLAYER_Final_Paket!" -ForegroundColor Green
