@echo off
cd /d "%~dp0..\backend"
if not exist venv\Scripts\python.exe (
    echo The project is not set up yet. Run setup.bat first.
    pause
    exit /b 1
)
venv\Scripts\python.exe manage.py backup_data %*
pause
