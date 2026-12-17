# TRKPTVPLAYER - Online Bootstrap Installer (Log Kayıtlı)
$LogFile = "C:\Users\ERDEM EV\Desktop\kurulum_log.txt"
Start-Transcript -Path $LogFile -Force

try {
    # Administrator yetkisi kontrolü
    if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Write-Host "Yönetici yetkisi gerekiyor, yetki isteniyor..." -ForegroundColor Yellow
        Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
        exit
    }

    $InstallDir = "C:\Program Files\TRKPTVPLAYER"
    $TempDir = "$env:TEMP\TRKPTVPLAYER_Setup"
    $ZipUrl = "https://github.com/erdemsamat232/TRKPTVPLAYER/archive/refs/heads/master.zip"
    $ZipPath = "$TempDir\master.zip"

    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host " TRKPTVPLAYER Online Kurulum Başlıyor..." -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan

    if (Test-Path $TempDir) {
        Remove-Item $TempDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $TempDir -Force | Out-Null

    Write-Host "GitHub'dan en son dosyalar indiriliyor..." -ForegroundColor Yellow
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $ZipUrl -OutFile $ZipPath
    Write-Host "İndirme tamamlandı." -ForegroundColor Green

    Write-Host "Arşiv dosyaları çıkartılıyor..." -ForegroundColor Yellow
    Expand-Archive -Path $ZipPath -DestinationPath $TempDir -Force

    $ExtractedFolder = Get-ChildItem -Path $TempDir -Directory | Select-Object -First 1
    $SourceAppDir = "$($ExtractedFolder.FullName)\TurkIPTV_Desktop_Tasinabilir"

    if (-not (Test-Path $SourceAppDir)) {
        Write-Error "Kurulum dosyaları arşivde bulunamadı: $SourceAppDir"
        Pause
        exit
    }

    if (-not (Test-Path $InstallDir)) {
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    }

    Write-Host "Dosyalar kuruluyor ($InstallDir)..." -ForegroundColor Green
    Copy-Item -Path "$SourceAppDir\*" -Destination $InstallDir -Recurse -Force

    # Kısayollar
    $DesktopPath = [Environment]::GetFolderPath("Desktop")
    $ShortcutPath = "$DesktopPath\TRKPTVPLAYER.lnk"
    $WScriptShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
    $Shortcut.TargetPath = "$InstallDir\TurkIPTV_Desktop.exe"
    $Shortcut.WorkingDirectory = $InstallDir
    $Shortcut.IconLocation = "$InstallDir\icon.ico"
    $Shortcut.Description = "TRKPTVPLAYER IPTV Oynatıcı"
    $Shortcut.Save()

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

    Remove-Item $TempDir -Recurse -Force

    Write-Host "========================================" -ForegroundColor Green
    Write-Host " Kurulum Başarıyla Tamamlandı!" -ForegroundColor Green
    Write-Host " Masaüstüne kısayol eklendi." -ForegroundColor Green
    Write-Host " Program: $InstallDir" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
}
catch {
    Write-Error "HATA OLUŞTU: $_"
    Write-Error $_.ScriptStackTrace
}
finally {
    Stop-Transcript
    Write-Host "Log dosyası masaüstüne kaydedildi: $LogFile" -ForegroundColor Cyan
    Pause
}
