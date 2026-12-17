if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

taskkill /F /IM pythonw.exe /T 2>$null
taskkill /F /IM python.exe /T 2>$null
taskkill /F /IM TurkIPTV_Desktop.exe /T 2>$null

$desktop = [Environment]::GetFolderPath('Desktop')
$rootPkg = "$desktop\TRKPTVPLAYER_Final_Paket"
$internalPkg = "$rootPkg\_internal"

$appdata = "$env:APPDATA\TurkIPDesktop"
if (Test-Path "$appdata\library.json") {
    Remove-Item "$appdata\library.json" -Force -ErrorAction SilentlyContinue
}

if (Test-Path $rootPkg) {
    Copy-Item "index.html" "$rootPkg\index.html" -Force
    if (Test-Path $internalPkg) {
        Copy-Item "index.html" "$internalPkg\index.html" -Force
        Copy-Item "TurkIPTV_Desktop_Tasinabilir\_internal\turk_iptv_desktop.py" "$internalPkg\turk_iptv_desktop.py" -Force
    }
}

Write-Output "Fresh clean deployment complete! Old lists wiped and GitHub sync button injected."
