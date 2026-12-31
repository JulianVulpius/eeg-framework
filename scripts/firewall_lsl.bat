@echo off
setlocal
net session >nul 2>&1
if errorlevel 1 (
    echo This script changes the Windows firewall and must run as administrator:
    echo right click on scripts\firewall_lsl.bat -^> "Run as administrator".
    pause
    exit /b 1
)

call :remove_rules
if /i "%~1"=="remove" (
    echo Firewall rules of the EEG framework removed.
    pause
    exit /b 0
)

netsh advfirewall firewall add rule name="EEG Framework - LSL (UDP)" dir=in action=allow protocol=UDP localport=16571-16604 profile=private,domain >nul || goto :error
netsh advfirewall firewall add rule name="EEG Framework - LSL (TCP)" dir=in action=allow protocol=TCP localport=16572-16604 profile=private,domain >nul || goto :error
netsh advfirewall firewall add rule name="EEG Framework - Engine smartwatch bridge (TCP 8001)" dir=in action=allow protocol=TCP localport=8001 profile=private,domain >nul || goto :error
netsh advfirewall firewall add rule name="EEG Framework - LabRecorder remote control (TCP 22345)" dir=in action=allow protocol=TCP localport=22345 profile=private,domain >nul || goto :error

echo.
echo Done. Rules for private and domain networks were added.
echo Important: in Windows the lab network must be set to "Private network"
echo (Settings -^> Network ^& Internet -^> your network -^> Network profile type).
echo Run this script on every computer that takes part (LabRecorder PC, device PCs).
pause
exit /b 0

:remove_rules
netsh advfirewall firewall delete rule name="EEG Framework - LSL (UDP)" >nul 2>&1
netsh advfirewall firewall delete rule name="EEG Framework - LSL (TCP)" >nul 2>&1
netsh advfirewall firewall delete rule name="EEG Framework - Engine smartwatch bridge (TCP 8001)" >nul 2>&1
netsh advfirewall firewall delete rule name="EEG Framework - LabRecorder remote control (TCP 22345)" >nul 2>&1
exit /b 0

:error
echo Adding a firewall rule FAILED - see the message above.
pause
exit /b 1
