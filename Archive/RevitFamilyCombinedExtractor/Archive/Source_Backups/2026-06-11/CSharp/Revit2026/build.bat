@echo off
setlocal
pushd "%~dp0"
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Debug"
set "DOTNET_EXE=D:\itti\mtc\dotnet-sdk-10\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=D:\itti\mtc\dotnet\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=dotnet"
"%DOTNET_EXE%" build "RevitFamilyCombinedExtractor2026.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1
set "SOURCE=bin\%CONFIGURATION%\net8.0-windows"
set "DEST=output\RevitFamilyCombinedExtractor"
if exist "output" rmdir /s /q "output"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "RevitFamilyCombinedExtractor.addin" "output\" >nul
xcopy /Y /I "%SOURCE%\*" "%DEST%\" >nul
echo Revit 2026 package: %CD%\output
popd
endlocal
