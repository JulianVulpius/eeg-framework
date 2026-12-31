@echo off
setlocal
cd /d "%~dp0"
title EEG Framework - Setup

set "PY="
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto :run
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY goto :no_python

:run
if not "%~1"=="" goto :console
%PY% tools\setup_window.py open-window >nul 2>nul
if "%ERRORLEVEL%"=="0" exit /b 0

:console
%PY% tools\project_setup.py %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%

:no_python
echo.
echo  Python 3.12 or newer was not found on this computer. Python is free.
echo.
where winget >nul 2>nul
if errorlevel 1 goto :python_by_hand
choice /c YN /n /m " Install Python automatically now (winget, needs the internet)? [Y/N] "
if errorlevel 2 goto :python_by_hand
winget install -e --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto :python_by_hand
echo.
echo  Python is installed. Windows finds it only in a new window:
echo  Please close this window and double-click setup.bat again.
pause
exit /b 3

:python_by_hand
echo  Please install Python from https://www.python.org/downloads/ and tick
echo  "Add python.exe to PATH". Then double-click setup.bat again.
echo  Help: docs\DEVELOPER.md, section 2.
pause
exit /b 1
