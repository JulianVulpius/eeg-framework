@echo off
setlocal
cd /d "%~dp0.."
title EEG Framework - Hilfepaket
set "PY=backend\venv\Scripts\python.exe"
if exist python\python.exe set "PY=python\python.exe"
if exist "%PY%" goto :run
set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python wurde nicht gefunden. Das Hilfepaket kann so nicht erstellt werden.
    echo  Bitte stattdessen der Person, die das EEG Framework betreut, ein Foto der Fehlermeldung schicken.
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
start "" "%PYW%" tools\hilfepaket.py
exit /b 0

:console
"%PY%" tools\hilfepaket.py %*
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
