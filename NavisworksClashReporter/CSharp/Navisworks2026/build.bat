@echo off
setlocal
pushd "%~dp0"

REM [USER CONFIG] Pass Debug or Release as the first argument. Default: Release.
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"

REM [PATH] Change this only when dotnet.exe is installed elsewhere.
REM If the file is not found, the script automatically uses dotnet from Windows PATH.
set "DOTNET_EXE=D:\itti\mtc\dotnet-sdk-10\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=dotnet"

"%DOTNET_EXE%" build "NavisworksClashReporter2026.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1

REM [DO NOT EDIT] These paths must match the project target and PackageContents.xml.
set "SOURCE=bin\%CONFIGURATION%\net48"
set "BUNDLE=%~dp0..\..\Release\NavisworksClashReporter2026.bundle"
set "DEST=%BUNDLE%\Contents\2026"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "PackageContents.xml" "%BUNDLE%\PackageContents.xml" >nul
if errorlevel 1 exit /b 1
REM [DEPENDENCY] Add another copy command here when a new runtime DLL is required.
copy /Y "%SOURCE%\NavisworksClashReporter.dll" "%DEST%\" >nul
if exist "%SOURCE%\NavisworksClashReporter.pdb" copy /Y "%SOURCE%\NavisworksClashReporter.pdb" "%DEST%\" >nul
copy /Y "%SOURCE%\HtmlAgilityPack.dll" "%DEST%\" >nul

echo Navisworks 2026 bundle: %BUNDLE%
popd
endlocal
