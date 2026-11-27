@echo off
title Install Zero-to-Agent Workbench Desktop Shortcut
cd /d "%~dp0"

echo ========================================================
echo   Installing Zero-to-Agent Workbench Desktop Shortcut
echo ========================================================

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" create_desktop_shortcut.py
    goto :done
)

if exist "%~dp0..\..\.venv\Scripts\python.exe" (
    "%~dp0..\..\.venv\Scripts\python.exe" create_desktop_shortcut.py
    goto :done
)

where python >nul 2>&1
if %errorlevel% equ 0 (
    python create_desktop_shortcut.py
    goto :done
)

where py >nul 2>&1
if %errorlevel% equ 0 (
    py create_desktop_shortcut.py
    goto :done
)

echo [NOTICE] Python 3 was not detected on PATH.
echo Launching automated installer (install.ps1)...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Local
if %errorlevel% equ 0 goto :done

echo [ERROR] Python 3 installation could not be completed automatically.
echo Please install Python 3.10+ from https://www.python.org/downloads/
pause
exit /b 1

:done
echo.
echo [DONE] You can now launch "Zero-to-Agent Workbench" from your Desktop!
timeout /t 4
