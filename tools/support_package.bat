@echo off
setlocal
cd /d "%~dp0.."
title EEG Framework - help package
set "PY=backend\venv\Scripts\python.exe"
if exist python\python.exe set "PY=python\python.exe"
if exist "%PY%" goto :run
set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python was not found. The help package cannot be made like this.
    echo  Please send a photo of the error message to the person who looks after the EEG Framework instead.
    pause
    exit /b 1
)
:run
if not "%~1"=="" goto :console
set "PYW="
if /i "%PY%"=="backend\venv\Scripts\python.exe" set "PYW=backend\venv\Scripts\pythonw.exe"
if /i "%PY%"=="python\python.exe" set "PYW=python\pythonw.exe"
if not defined PYW goto :console
if not exist "%PYW%" goto :console
start "" "%PYW%" tools\support_package.py
exit /b 0

:console
"%PY%" tools\support_package.py %*
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
