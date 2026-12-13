@echo off
setlocal
cd /d "%~dp0.."
title EEG Framework
if exist python\python.exe (
    python\python.exe -E -s tools\starten.py %*
    goto :done
)
if not exist backend\venv\Scripts\python.exe goto :nosetup
backend\venv\Scripts\python.exe tools\starten.py %*
:done
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%

:nosetup
echo.
echo  Das EEG Framework ist auf diesem Rechner noch nicht eingerichtet.
echo  Bitte zuerst setup.bat im Projektordner doppelklicken.
pause
exit /b 1
