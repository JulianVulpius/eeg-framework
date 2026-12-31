@echo off
setlocal
cd /d "%~dp0.."
title EEG Framework
if exist python\python.exe (
    python\python.exe -E -s tools\launch.py %*
    goto :done
)
if not exist backend\venv\Scripts\python.exe goto :nosetup
backend\venv\Scripts\python.exe tools\launch.py %*
:done
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%

:nosetup
echo.
echo  The EEG Framework is not set up on this computer yet.
echo  Please double-click setup.bat in the project folder first.
pause
exit /b 1
