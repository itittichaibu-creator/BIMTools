@echo off
setlocal
cd /d "%~dp0"

rem [USER CONFIG] Optional first argument: Debug or Release. Default is Release.
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"
rem [VERSION] Project, target framework, and package name must match this Revit version.
set "PROJECT=MTC_1ClickPlot.Revit2024.csproj"
rem [PATH] Relative Release destination. Keep this aligned with the root README structure.
set "OUTPUT=%~dp0..\..\Release\Revit2024"
set "ADDIN_DIR=%OUTPUT%\MTC_1ClickPlot"

if exist "%OUTPUT%" rmdir /s /q "%OUTPUT%"
dotnet build "%PROJECT%" -c "%CONFIGURATION%"
if errorlevel 1 exit /b %errorlevel%

mkdir "%ADDIN_DIR%"
copy /y "MTC_1ClickPlot.addin" "%OUTPUT%\MTC_1ClickPlot.addin" >nul
xcopy /e /i /y "bin\%CONFIGURATION%\*" "%ADDIN_DIR%\" >nul

echo Package ready: %OUTPUT%
endlocal
