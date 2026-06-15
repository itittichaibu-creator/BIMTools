@echo off
echo ========================================================
echo        Revit Family Tracker Automation (Starting...)
echo ========================================================
echo.
echo Please wait while the Python script is running in the background.
echo Microsoft Excel will be opened silently to preserve formatting...
echo.

python "D:\itti\mtc\internal\mecimproveprocess\update_family_status.py"

echo.
echo ========================================================
echo        Process Completed!
echo ========================================================
pause
