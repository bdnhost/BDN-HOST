@echo off
title BDN HOST SMS Dashboard
echo ===============================================
echo        BDN HOST SMS DASHBOARD - Starting
echo ===============================================
echo.

:: Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

:: Start the Flask server in background
echo Starting Flask server...
start /B python app.py

:: Wait for server to start
echo Waiting for server to initialize...
timeout /t 5 /nobreak >nul

:: Open browser to the application
echo Opening browser...
start http://localhost:5000

:: Show status
echo.
echo ===============================================
echo          BDN HOST SMS DASHBOARD - READY!
echo ===============================================
echo.
echo The application is now running at: http://localhost:5000
echo.
echo Default admin user should be available.
echo To stop the server, close this window or press Ctrl+C in the terminal.
echo.
echo Press any key to exit this window (server will keep running)...
pause >nul

echo Server is still running in background...
echo You can now access: http://localhost:5000
pause
