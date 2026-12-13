@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0.."
if not exist "test-results" mkdir "test-results"
set "ORDER=test-results\testauftrag.txt"
set "DONE=test-results\testauftrag-fertig.txt"
if exist "%DONE%" del "%DONE%"
if exist "%DONE%.tmp" del "%DONE%.tmp"
if exist "%ORDER%" goto :order
call test.bat alles
>"%DONE%" echo alles = !ERRORLEVEL!
goto :done

:order
for /f "usebackq eol=; tokens=*" %%L in ("%ORDER%") do (
    echo.
    echo ==== test.bat %%L ====
    call test.bat %%L
    >>"%DONE%.tmp" echo %%L = !ERRORLEVEL!
)
if exist "%DONE%.tmp" (move /y "%DONE%.tmp" "%DONE%" >nul) else (>"%DONE%" echo keine Zeilen im Testauftrag)

:done
echo.
echo Fertig. Zusammenfassung: test-results\letzter-lauf.txt   Ergebnis je Zeile: %DONE%
echo Dieses Fenster schliesst sich nach 2 Minuten von selbst (oder eine Taste druecken).
timeout /t 120 >nul
