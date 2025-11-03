@echo off
echo ====================================
echo  Fixing Database - Adding door_open column
echo ====================================
echo.
python fix_database.py
echo.
echo Press any key to exit...
pause >nul

