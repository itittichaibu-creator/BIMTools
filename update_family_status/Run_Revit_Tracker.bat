@echo off
setlocal
rem [PATH] This launcher uses paths relative to its own Root folder.
rem Keep this BAT file beside the Python folder. This tool does not use config.json.
cd /d "%~dp0"

echo ========================================================
echo        Revit Family Tracker Automation
echo ========================================================
echo.

set "SCRIPT=%~dp0Python\update_family_status.py"

if not exist "%SCRIPT%" (
    echo ERROR: Python script was not found:
    echo        %SCRIPT%
    pause
    exit /b 1
)

rem [DEPENDENCY] Python Launcher (py) is preferred; python.exe from PATH is the fallback.
where py >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_EXE=py"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python was not found in PATH.
        echo Install Python and pywin32, then run this file again.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=python"
)

echo Running: %SCRIPT%
echo.
%PYTHON_EXE% "%SCRIPT%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo Process completed successfully.
) else (
    echo Process failed with exit code %EXIT_CODE%.
)
echo ========================================================
pause
exit /b %EXIT_CODE%
