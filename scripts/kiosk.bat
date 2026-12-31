@echo off
cd /d "%~dp0.."

if not defined EEG_APP_PORT set "EEG_APP_PORT=5173"
set "URL=http://localhost:%EEG_APP_PORT%/"
set "PROFILE=%LOCALAPPDATA%\eeg-framework-kiosk"
set "BROWSER="
set "KIND="

if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "BROWSER=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not defined BROWSER if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "BROWSER=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if defined BROWSER set "KIND=edge"

if not defined BROWSER if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "BROWSER=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined BROWSER if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "BROWSER=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined BROWSER if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "BROWSER=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if not defined KIND if defined BROWSER set "KIND=chrome"

if not defined BROWSER goto :nobrowser

if "%KIND%"=="edge" (
    start "" "%BROWSER%" --kiosk "%URL%" --edge-kiosk-type=fullscreen --no-first-run --user-data-dir="%PROFILE%"
) else (
    start "" "%BROWSER%" --kiosk "%URL%" --no-first-run --disable-pinch --overscroll-history-navigation=0 --user-data-dir="%PROFILE%"
)
exit /b 0

:nobrowser
echo Neither Microsoft Edge nor Google Chrome was found. Open %URL% in a browser and press F11.
pause
exit /b 1
