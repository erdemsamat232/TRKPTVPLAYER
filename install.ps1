# TRKPTVPLAYER - Gerçek Kurulum Scripti (Real Installer)
# Administrator yetkisi kontrolü
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "Yönetici yetkisi gerekiyor, yetki isteniyor..." -ForegroundColor Yellow
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

$SourceDir = "$PSScriptRoot\TurkIPTV_Desktop_Tasinabilir"
$InstallDir = "C:\Program Files\TRKPTVPLAYER"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " TRKPTVPLAYER Gerçek Kurulum Başlıyor..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if (-not (Test-Path $SourceDir)) {
    Write-Error "Kaynak klasör bulunamadı: $SourceDir"
    Pause
    exit
}

# Hedef klasörü oluştur
if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}

Write-Host "Dosyalar kopyalanıyor ($InstallDir)..." -ForegroundColor Green
Copy-Item -Path "$SourceDir\*" -Destination $InstallDir -Recurse -Force

# Masaüstü kısayolu oluşturma
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = "$DesktopPath\TRKPTVPLAYER.lnk"
$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "$InstallDir\TurkIPTV_Desktop.exe"
$Shortcut.WorkingDirectory = $InstallDir
$Shortcut.IconLocation = "$InstallDir\icon.ico"
$Shortcut.Description = "TRKPTVPLAYER IPTV Oynatıcı"
$Shortcut.Save()

# Başlat Menüsü kısayolu oluşturma
$StartMenuPath = "$env:ProgramData\Microsoft\Windows\Start Menu\Programs"
$StartShortcutPath = "$StartMenuPath\TRKPTVPLAYER.lnk"
if (Test-Path $StartMenuPath) {
    $StartShortcut = $WScriptShell.CreateShortcut($StartShortcutPath)
    $StartShortcut.TargetPath = "$InstallDir\TurkIPTV_Desktop.exe"
    $StartShortcut.WorkingDirectory = $InstallDir
    $StartShortcut.IconLocation = "$InstallDir\icon.ico"
    $StartShortcut.Description = "TRKPTVPLAYER IPTV Oynatıcı"
    $StartShortcut.Save()
}

Write-Host "========================================" -ForegroundColor Green
Write-Host " Kurulum Başarıyla Tamamlandı!" -ForegroundColor Green
Write-Host " Masaüstüne kısayol eklendi." -ForegroundColor Green
Write-Host " Program: $InstallDir" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Pause
