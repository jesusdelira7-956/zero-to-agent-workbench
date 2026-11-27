@echo off
title Zero-to-Agent Workbench - Fast Installer
cd /d "%~dp0"

echo ====================================================================
echo   Zero-to-Agent Workbench (JesseInTheLab) - 1-Click Installer
echo ====================================================================
echo.

if exist "%~dp0install.ps1" (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Local
) else (
    echo Downloading and launching installer...
    powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; irm https://raw.githubusercontent.com/jesusdelira7-956/zero-to-agent-workbench/main/install.ps1 | iex"
)

if %errorlevel% neq 0 (
    echo.
    echo [!] Installation encountered an issue.
    pause
)
