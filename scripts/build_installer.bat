@echo off
setlocal
cd /d "%~dp0.."
if not exist backend\venv\Scripts\python.exe goto :nosetup
backend\venv\Scripts\python.exe tools\build_installer.py %*
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" (
    echo.
    echo  Done. This window closes by itself in a moment.
    timeout /t 10 >nul
    exit /b 0
)
pause
exit /b %RESULT%

:nosetup
echo.
echo  The EEG Framework is not set up on this computer yet.
echo  Please double-click setup.bat in the project folder first.
pause
exit /b 1
