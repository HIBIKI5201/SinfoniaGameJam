@echo off
rem Double-click this file after cloning to set up the repository (git submodules, git config)
rem and then the Unity project template (SinfoniaGameJam_Unity\Setup.bat).
rem Pass -Check to only verify without changing anything.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\Setup-Repository.ps1" %*
pause
