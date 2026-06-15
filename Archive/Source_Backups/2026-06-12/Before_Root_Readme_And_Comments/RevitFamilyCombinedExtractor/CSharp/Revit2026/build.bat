@echo off
setlocal
pushd "%~dp0"
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"
set "DOTNET_EXE=D:\itti\mtc\dotnet-sdk-10\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=D:\itti\mtc\dotnet\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=dotnet"
"%DOTNET_EXE%" build "RevitFamilyCombinedExtractor2026.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1
set "SOURCE=bin\%CONFIGURATION%\net8.0-windows"
set "OUTPUT=%~dp0..\..\Release\Revit2026"
set "DEST=%OUTPUT%\RevitFamilyCombinedExtractor"
if exist "%OUTPUT%" rmdir /s /q "%OUTPUT%"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "RevitFamilyCombinedExtractor.addin" "%OUTPUT%\" >nul
xcopy /Y /I "%SOURCE%\*" "%DEST%\" >nul
echo Revit 2026 package: %OUTPUT%
popd
endlocal
