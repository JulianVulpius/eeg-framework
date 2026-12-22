@echo off
cd /d "%~dp0"

set "EEG_LAN="
set "EEG_DEV="
set "OPEN_KIOSK="
set "OPEN_LSL="
for %%A in (%*) do (
    if /i "%%~A"=="lan" set "EEG_LAN=1"
    if /i "%%~A"=="dev" set "EEG_DEV=1"
    if /i "%%~A"=="kiosk" set "OPEN_KIOSK=1"
    if /i "%%~A"=="lsl" set "OPEN_LSL=1"
)

if not exist backend\venv\Scripts\python.exe goto :nosetup
if not exist engine\venv\Scripts\python.exe goto :nosetup
if not exist frontend\node_modules goto :nosetup

pushd backend
venv\Scripts\python.exe manage.py server_check --pending
venv\Scripts\python.exe manage.py server_check
if errorlevel 1 (
    popd
    pause
    exit /b 1
)
venv\Scripts\python.exe manage.py restore_backup --pending
venv\Scripts\python.exe manage.py backup_data --auto
popd

if defined EEG_LAN if not defined EEG_DEV goto :serve

if defined EEG_LAN (
    echo Lab network mode with development servers: the address for other devices appears in the frontend
    echo window under "Network". Windows may ask once whether Node.js may use the network: allow it for
    echo private networks.
)

start "Backend (Django :8000)" cmd /k "cd /d "%~dp0backend" && venv\Scripts\python.exe manage.py migrate --no-input & venv\Scripts\python.exe manage.py cleanup_logs & venv\Scripts\python.exe manage.py runserver"
start "Engine (FastAPI :8001)" cmd /k "cd /d "%~dp0engine" && venv\Scripts\python.exe main.py"
start "Frontend (Vue :5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 6 /nobreak >nul
set "EEG_APP_PORT=5173"
goto :open

:serve
echo Lab network mode: other computers and tablets open http://^<this computer^>:8000
echo (the exact address is shown in the window "EEG Framework (:8000)").
echo Checking whether the frontend has to be built ...
pushd frontend
call node scripts\build-if-needed.mjs
if errorlevel 1 (
    popd
    echo The frontend could not be built - see the messages above.
    pause
    exit /b 1
)
popd
start "EEG Framework (:8000)" cmd /k "cd /d "%~dp0backend" && venv\Scripts\python.exe manage.py migrate --no-input & venv\Scripts\python.exe manage.py cleanup_logs & venv\Scripts\python.exe serve.py"
start "Engine (FastAPI :8001)" cmd /k "cd /d "%~dp0engine" && venv\Scripts\python.exe main.py"
timeout /t 4 /nobreak >nul
set "EEG_APP_PORT=8000"

:open
if defined OPEN_LSL call :labrecorder
if defined OPEN_KIOSK (
    call "%~dp0kiosk.bat"
    exit /b 0
)
start "" http://localhost:%EEG_APP_PORT%
exit /b 0

:labrecorder
set "LR_EXE=%LABRECORDER_EXE%"
if not defined LR_EXE set "LR_EXE=%~dp0tools\LabRecorder\LabRecorder.exe"
if not exist "%LR_EXE%" (
    echo LabRecorder not found: "%LR_EXE%"
    echo Download it free from https://github.com/labstreaminglayer/App-LabRecorder/releases
    echo and unzip it to the folder tools\LabRecorder ^(see docs\DEVELOPER.md, section 4^).
    exit /b 0
)
set "LSLAPICFG=%~dp0engine\lsl_api.cfg"
start "" "%LR_EXE%"
echo LabRecorder started. Tick "EnableRCS" in LabRecorder so the app can start and stop it.
exit /b 0

:nosetup
echo The project is not set up yet. Run setup.bat first.
pause
exit /b 1
