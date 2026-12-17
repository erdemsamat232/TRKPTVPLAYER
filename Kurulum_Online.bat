@echo off
title TRKPTVPLAYER - Online Kurulum
cls
echo TRKPTVPLAYER GitHub Kurulum Sihirbazi Baslatiliyor...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_online.ps1"
pause
