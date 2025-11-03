@echo off
cd /d "C:\Users\User\Desktop\BDN-HOST"
call venv\Scripts\activate.bat
echo Starting BDN-HOST SMS Dashboard...
echo This will automatically load environment variables from .env file
echo Visit: http://localhost:5000
echo.
python main.py
pause
