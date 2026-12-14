@echo off
setlocal
powershell -NoExit -ExecutionPolicy Bypass -File "%~dp0..\start-project.ps1" %*
