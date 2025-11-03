@echo off
echo ============================================================
echo        BDN-HOST SMS Dashboard - Local Setup Guide
echo ============================================================
echo.
echo This script will help you run the BDN-HOST SMS Dashboard locally
echo.
echo Prerequisites:
echo 1. Python 3.11+ installed
echo 2. Dependencies installed (run install.bat if needed)
echo 3. Virtual environment activated
echo.
echo Steps:
echo 1. Activate virtual environment: venv\Scripts\activate
echo 2. Start the application: python main.py
echo.
echo Press any key to activate virtual environment and start the app...
pause

echo.
echo Activating virtual environment...
call venv\Scripts\activate

echo.
echo Starting BDN-HOST SMS Dashboard...
echo Visit: http://localhost:5000
echo.
echo Current environment variables loaded:
if exist .env (
    echo .env file found - loading environment variables...
    python -c "
import os
if os.path.exists('.env'):
    with open('.env', 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip().strip('\"\'')
                print(f'  {key.strip()} = {value.strip()[:50]}...' if len(value.strip()) > 50 else f'  {key.strip()} = {value.strip()}')
"

echo.
echo Starting application on port 5000...
python main.py

echo.
echo Application stopped.
pause
