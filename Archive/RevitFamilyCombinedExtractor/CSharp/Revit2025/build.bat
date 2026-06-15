@echo off
setlocal
pushd "%~dp0"
rem [USER CONFIG] Optional first argument: Debug or Release. Default is Release.
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"
rem [PATH] SDK fallback list. Update only when the local .NET SDK location changes.
set "DOTNET_EXE=D:\itti\mtc\dotnet-sdk-10\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=D:\itti\mtc\dotnet\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=dotnet"
rem [VERSION] Project and target output below are for Revit 2025 only.
"%DOTNET_EXE%" build "RevitFamilyCombinedExtractor2025.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1
set "SOURCE=bin\%CONFIGURATION%\net8.0-windows"
rem [PATH] Release destination follows the root folder standard.
set "OUTPUT=%~dp0..\..\Release\Revit2025"
set "DEST=%OUTPUT%\RevitFamilyCombinedExtractor"
if exist "%OUTPUT%" rmdir /s /q "%OUTPUT%"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "RevitFamilyCombinedExtractor.addin" "%OUTPUT%\" >nul
xcopy /Y /I "%SOURCE%\*" "%DEST%\" >nul
echo Revit 2025 package: %OUTPUT%
popd
endlocal
