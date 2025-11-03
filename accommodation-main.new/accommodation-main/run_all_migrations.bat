@echo off
echo ================================================
echo  Running All Database Migrations
echo ================================================
echo.
echo [1/2] Adding door_open column to rooms table...
python fix_database.py
echo.
echo [2/2] Adding room_id column to card_users table...
python add_room_to_card_users.py
echo.
echo ================================================
echo  All migrations completed!
echo ================================================
echo.
echo Press any key to exit...
pause >nul

