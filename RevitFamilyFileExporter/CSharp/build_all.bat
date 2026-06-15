@echo off
echo === Building ALL Versions for RevitFamilyFileExporter ===

echo.
echo Building 2024...
cd Revit2024
call build.bat
cd ..

echo.
echo Building 2025...
cd Revit2025
call build.bat
cd ..

echo.
echo Building 2026...
cd Revit2026
call build.bat
cd ..

echo.
echo === All Builds Completed successfully! ===
pause
