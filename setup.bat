@echo off
setlocal
cd /d "%~dp0"
title EEG Framework - Einrichten

set "PY="
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto :run
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY goto :no_python

:run
if not "%~1"=="" goto :console
set "PYW="
for /f "delims=" %%P in ('%PY% tools\einrichtfenster.py pruefe-browser 2^>nul') do set "PYW=%%P"
if not defined PYW goto :console
start "" "%PYW%" tools\einrichtfenster.py
exit /b 0

:console
%PY% tools\einrichten.py %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%

:no_python
echo.
echo  Python 3.12 oder neuer wurde auf diesem Rechner nicht gefunden. Python ist kostenlos.
echo.
where winget >nul 2>nul
if errorlevel 1 goto :python_by_hand
choice /c JN /n /m " Python jetzt automatisch installieren (winget, braucht Internet)? [J/N] "
if errorlevel 2 goto :python_by_hand
winget install -e --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto :python_by_hand
echo.
echo  Python ist installiert. Windows findet es erst in einem neuen Fenster:
echo  Bitte dieses Fenster schliessen und setup.bat noch einmal doppelklicken.
pause
exit /b 3

:python_by_hand
echo  Bitte Python von https://www.python.org/downloads/ installieren und dabei
echo  "Add python.exe to PATH" ankreuzen. Danach setup.bat noch einmal doppelklicken.
echo  Hilfe: docs\DEVELOPER.md, Abschnitt 2.
pause
exit /b 1
