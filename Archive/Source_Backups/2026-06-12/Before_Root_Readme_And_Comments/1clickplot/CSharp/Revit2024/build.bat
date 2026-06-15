@echo off
setlocal
cd /d "%~dp0"

set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"
set "PROJECT=MTC_1ClickPlot.Revit2024.csproj"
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
