@echo off
cls
color 0A
echo.
echo ========================================================================
echo           AUTOMATIC SYSTEM RESET - ACCOMMODATION SYSTEM
echo ========================================================================
echo.
echo This script will automatically:
echo   [1] Delete ALL cards, users, visitors, logs
echo   [2] Reset all 20 rooms to vacant
echo   [3] Verify entry/exit works
echo   [4] Restart Flask server
echo.
echo ========================================================================
echo.
echo WARNING: This will delete EVERYTHING from the database!
echo          (Admin accounts will be preserved)
echo.
pause
echo.

REM Step 1: Database Reset
echo ========================================================================
echo STEP 1/4: Resetting Database...
echo ========================================================================
echo.
echo Type: DELETE EVERYTHING
echo.
python complete_database_reset.py
if errorlevel 1 (
    color 0C
    echo.
    echo ERROR: Database reset failed!
    echo Please check the error messages above.
    pause
    exit /b 1
)

echo.
echo Press any key to continue to verification...
pause >nul

REM Step 2: Verify System
cls
echo ========================================================================
echo STEP 2/4: Verifying System...
echo ========================================================================
echo.
python verify_entry_exit_realtime.py
if errorlevel 1 (
    color 0E
    echo.
    echo WARNING: Some verification tests failed.
    echo The system may still work, but check the messages above.
    echo.
    pause
)

echo.
echo Press any key to restart Flask server...
pause >nul

REM Step 3: Kill any existing Flask processes
cls
echo ========================================================================
echo STEP 3/4: Stopping existing Flask server (if running)...
echo ========================================================================
echo.
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *app.py*" 2>nul
if errorlevel 1 (
    echo No Flask server was running.
) else (
    echo Flask server stopped.
)
timeout /t 2 >nul

REM Step 4: Start Flask Server
cls
color 0A
echo ========================================================================
echo STEP 4/4: Starting Flask Server...
echo ========================================================================
echo.
echo Flask server is starting on: http://192.168.137.12:5000
echo.
echo ========================================================================
echo                    SYSTEM IS READY!
echo ========================================================================
echo.
echo Available Rooms: 20
echo Entry/Exit: READY
echo Real-time Updates: ENABLED
echo.
echo Next Steps:
echo   1. Open browser: http://192.168.137.12:5000
echo   2. Login with admin credentials
echo   3. Add a new card user
echo   4. Test entry/exit with ESP32
echo.
echo ========================================================================
echo.
echo Press Ctrl+C to stop Flask server when done
echo.
echo ========================================================================
echo.

REM Start Flask server
python app.py

REM If Flask exits, show message
echo.
color 0E
echo ========================================================================
echo Flask server stopped.
echo ========================================================================
pause







