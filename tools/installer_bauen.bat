@echo off
setlocal
cd /d "%~dp0.."
if not exist backend\venv\Scripts\python.exe goto :nosetup
backend\venv\Scripts\python.exe tools\installer_bauen.py %*
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" (
    echo.
    echo  Fertig. Dieses Fenster schliesst sich gleich von selbst.
    timeout /t 10 >nul
    exit /b 0
)
pause
exit /b %RESULT%

:nosetup
echo.
echo  Das EEG Framework ist auf diesem Rechner noch nicht eingerichtet.
echo  Bitte zuerst setup.bat im Projektordner doppelklicken.
pause
exit /b 1
