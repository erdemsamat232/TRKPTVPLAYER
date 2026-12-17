@echo off
title TRKPTVPLAYER - Gercek Kurulum
cls
echo TRKPTVPLAYER Kurulum Sihirbazi Baslatiliyor...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
pause
