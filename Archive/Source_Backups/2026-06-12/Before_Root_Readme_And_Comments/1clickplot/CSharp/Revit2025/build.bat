@echo off
setlocal
cd /d "%~dp0"

set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"

set "PROJECT=MTC_1ClickPlot.Revit2025.csproj"
set "TARGET=net8.0-windows"
set "OUTPUT=%~dp0..\..\Release\Revit2025"
set "ADDIN_DIR=%OUTPUT%\MTC_1ClickPlot"
set "DOTNET_EXE=D:\itti\mtc\dotnet\dotnet.exe"

if not exist "%DOTNET_EXE%" (
    echo ERROR: .NET SDK not found at "%DOTNET_EXE%".
    exit /b 1
)

if exist "%OUTPUT%" rmdir /s /q "%OUTPUT%"
if exist "%OUTPUT%" (
    echo ERROR: Could not clean output folder "%OUTPUT%".
    exit /b 1
)

"%DOTNET_EXE%" build "%PROJECT%" -c "%CONFIGURATION%"
if errorlevel 1 exit /b %errorlevel%

mkdir "%ADDIN_DIR%"
if errorlevel 1 exit /b %errorlevel%

copy /y "MTC_1ClickPlot.addin" "%OUTPUT%\MTC_1ClickPlot.addin" >nul
if errorlevel 1 exit /b %errorlevel%

xcopy /e /i /y "bin\%CONFIGURATION%\%TARGET%\*" "%ADDIN_DIR%\" >nul
if errorlevel 1 exit /b %errorlevel%

if not exist "%ADDIN_DIR%\MTC_1ClickPlot.dll" (
    echo ERROR: Package DLL was not created.
    exit /b 1
)

echo Package ready: %OUTPUT%
endlocal
