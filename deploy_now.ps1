if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

$dest = "C:\Program Files\TRKPTVPLAYER"
if (-not (Test-Path $dest)) {
    New-Item -ItemType Directory -Path $dest -Force
}

Copy-Item "TRKPTVPLAYER.exe" "$dest\TRKPTVPLAYER.exe" -Force
Copy-Item "index.html" "$dest\index.html" -Force
if (Test-Path "icon.ico") {
    Copy-Item "icon.ico" "$dest\icon.ico" -Force
}

Write-Host "Deployment successful!" -ForegroundColor Green
