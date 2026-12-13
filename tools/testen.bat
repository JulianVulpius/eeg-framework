@echo off
setlocal
cd /d "%~dp0.."
title EEG Framework - Tests
set "PY=backend\venv\Scripts\python.exe"
if exist "%PY%" goto :run
set "PY=python"
python -c "import sys" >nul 2>nul
if errorlevel 1 goto :nosetup

:run
"%PY%" tools\testfenster.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%

:nosetup
echo.
echo  Python wurde nicht gefunden. Bitte zuerst setup.bat im Projektordner doppelklicken.
pause
exit /b 1
