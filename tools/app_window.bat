@echo off
setlocal
cd /d "%~dp0.."
if not exist backend\venv\Scripts\pythonw.exe goto :nosetup
if /i "%~1"=="probe" goto :probe
start "" backend\venv\Scripts\pythonw.exe tools\app_window.py %*
exit /b 0

:probe
backend\venv\Scripts\python.exe tools\app_window.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%

:nosetup
echo.
echo  The EEG Framework is not set up on this computer yet.
echo  Please double-click setup.bat in the project folder first.
pause
exit /b 1
