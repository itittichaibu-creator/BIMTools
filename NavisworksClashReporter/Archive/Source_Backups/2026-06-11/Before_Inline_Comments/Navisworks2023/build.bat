@echo off
setlocal
pushd "%~dp0"

set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"
set "DOTNET_EXE=D:\itti\mtc\dotnet-sdk-10\dotnet.exe"
if not exist "%DOTNET_EXE%" set "DOTNET_EXE=dotnet"

"%DOTNET_EXE%" build "NavisworksClashReporter2023.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1

set "SOURCE=bin\%CONFIGURATION%\net48"
set "BUNDLE=%~dp0..\..\Release\NavisworksClashReporter2023.bundle"
set "DEST=%BUNDLE%\Contents\2023"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "PackageContents.xml" "%BUNDLE%\PackageContents.xml" >nul
if errorlevel 1 exit /b 1
copy /Y "%SOURCE%\NavisworksClashReporter.dll" "%DEST%\" >nul
if exist "%SOURCE%\NavisworksClashReporter.pdb" copy /Y "%SOURCE%\NavisworksClashReporter.pdb" "%DEST%\" >nul
copy /Y "%SOURCE%\HtmlAgilityPack.dll" "%DEST%\" >nul

echo Navisworks 2023 bundle: %BUNDLE%
popd
endlocal
