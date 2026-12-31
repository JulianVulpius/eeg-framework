@echo off
cd /d "%~dp0.."
if not exist backend\venv\Scripts\python.exe (
    echo The project is not set up yet. Run setup.bat first.
    pause
    exit /b 1
)
if "%~1"=="" (
    cd /d "%~dp0..\backend"
    venv\Scripts\python.exe manage.py restore_backup
    pause
    exit /b 0
)
set "ZIP=%~1"
if exist "%~f1" set "ZIP=%~f1"
cd /d "%~dp0..\backend"
venv\Scripts\python.exe manage.py restore_backup "%ZIP%" && venv\Scripts\python.exe manage.py migrate
pause
