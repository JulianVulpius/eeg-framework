@echo off
setlocal
cd /d "%~dp0"
set "PY=backend\venv\Scripts\python.exe"
if exist "%PY%" goto :run
set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Run setup.bat first - see docs\DEVELOPER.md, section 2.
    pause
    exit /b 1
)

:run
"%PY%" tools\run_tests.py %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
