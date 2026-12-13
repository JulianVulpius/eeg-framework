@echo off
setlocal
cd /d "%~dp0.."
if not exist backend\venv\Scripts\pythonw.exe goto :nosetup
if /i "%~1"=="probe" goto :probe
start "" backend\venv\Scripts\pythonw.exe tools\fenster.py %*
exit /b 0

:probe
backend\venv\Scripts\python.exe tools\fenster.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%

:nosetup
echo.
echo  Das EEG Framework ist auf diesem Rechner noch nicht eingerichtet.
echo  Bitte zuerst setup.bat im Projektordner doppelklicken.
pause
exit /b 1
