if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

Copy-Item "TurkIPTV_Desktop_Tasinabilir\_internal\python311.dll" "C:\Program Files\TRKPTVPLAYER\_internal\python311.dll" -Force
Write-Host "python311.dll restored successfully!" -ForegroundColor Green
