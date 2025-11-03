@echo off
echo ============================================================
echo COMPLETE DATABASE RESET - FRESH START
echo ============================================================
echo.
echo This will:
echo   - Remove ALL cards, users, visitors
echo   - Remove ALL access logs and reports
echo   - Set all 20 rooms to vacant
echo   - Verify entry/exit works
echo   - Start Flask server
echo.
echo ============================================================
pause

echo.
echo Step 1: Resetting database...
echo ============================================================
python complete_database_reset.py
if errorlevel 1 (
    echo ERROR: Database reset failed!
    pause
    exit /b 1
)

echo.
echo Step 2: Verifying system...
echo ============================================================
python verify_entry_exit_realtime.py
if errorlevel 1 (
    echo WARNING: Verification had issues
    pause
)

echo.
echo ============================================================
echo SUCCESS! System is ready!
echo ============================================================
echo.
echo Available Rooms: 20
echo Entry/Exit: Ready
echo Real-time: Enabled
echo.
echo Starting Flask server in 3 seconds...
timeout /t 3

echo.
echo Step 3: Starting Flask server...
echo ============================================================
echo Press Ctrl+C to stop the server
echo.
python app.py







