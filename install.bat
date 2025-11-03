@echo off
echo ============================================================
echo     BDN-HOST SMS Dashboard - Automated Installation Script
echo ============================================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11+ from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [✓] Python is installed
python --version
echo.

:: Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Current Python version: %PYTHON_VERSION%
echo.

:: Create virtual environment
echo Creating virtual environment...
if exist venv rmdir /s /q venv
python -m venv venv
if %ERRORLEVEL% neq 0 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo [✓] Virtual environment created
echo.

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if %ERRORLEVEL% neq 0 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo [✓] Virtual environment activated
echo.

:: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo.

:: Install dependencies - FIXED: No longer using pyproject.toml
echo Installing core Flask packages...
pip install flask flask-sqlalchemy flask-login flask-wtf flask-cors
if %ERRORLEVEL% neq 0 goto :error

echo Installing database packages...
pip install sqlalchemy alembic psycopg2-binary
if %ERRORLEVEL% neq 0 goto :error

echo Installing utilities...
pip install gunicorn pandas openpyxl requests python-dotenv
if %ERRORLEVEL% neq 0 goto :error

echo Installing web scraping...
pip install beautifulsoup4 lxml trafilatura httpx aiofiles
if %ERRORLEVEL% neq 0 goto :error

echo Installing SMS and communication...
pip install twilio openai sendgrid python-telegram-bot
if %ERRORLEVEL% neq 0 goto :error

echo Installing AI and automation...
pip install fake-useragent playwright crawlee
if %ERRORLEVEL% neq 0 goto :error

echo Installing additional packages...
pip install email-validator flask-migrate werkzeug wtforms
if %ERRORLEVEL% neq 0 goto :error

echo Installing Google integrations...
pip install gspread oauth2client
if %ERRORLEVEL% neq 0 goto :error

echo Installing timezone support...
pip install pytz
if %ERRORLEVEL% neq 0 goto :error

echo Installing automation...
pip install asyncio

echo [✓] Dependencies installed successfully
echo.
goto :success

:error
echo ERROR: Failed to install dependencies
echo Please check the error messages above and try installing manually
echo.
pause
exit /b 1

:success
:: CRITICAL: Create .env file FIRST - before loading app.py
echo Creating .env file from template...
if not exist .env (
    copy .env.example .env
    echo [✓] .env file created from .env.example
    echo IMPORTANT: Please edit .env file with your actual API keys and settings
) else (
    echo [✓] .env file already exists
)
echo.

:: Create instance directory if it doesn't exist
if not exist instance mkdir instance
echo [✓] Instance directory ready
echo.

:: Create logs directory
if not exist logs mkdir logs
echo [✓] Logs directory created
echo.

:: Load environment variables - needed for app.py
echo Loading environment variables...
set FLASK_ENV=development
echo [✓] Environment variables loaded
echo.

:: Now safely initialize database with .env loaded
echo Initializing database...
python -c "from app import app; from models import db; app.app_context().push(); db.create_all(); print('Database initialized successfully')"
if %ERRORLEVEL% neq 0 (
    echo WARNING: Database initialization had issues
    echo This might be due to missing environment variables in .env file
    echo Please ensure SESSION_SECRET is set in your .env file
)
echo.

:: Create admin user - now safe with .env loaded
echo Creating default admin user...
python -c "from app import app; from models import User, db; app.app_context().push(); admin = User.query.filter_by(username='admin').first(); 
if not admin: 
    admin = User(username='admin', email='admin@localhost', is_admin=True); 
    admin.set_password('admin123'); 
    db.session.add(admin); 
    db.session.commit(); 
    print('Admin user created: admin/admin123')
else: 
    print('Admin user already exists')"
echo.

:: Create startup script
echo Creating startup script...
echo @echo off > start.bat
echo call venv\Scripts\activate.bat >> start.bat
echo python main.py >> start.bat
echo pause >> start.bat

echo @echo off > dev.bat
echo call venv\Scripts\activate.bat >> dev.bat
echo set FLASK_APP=main.py >> dev.bat
echo set FLASK_ENV=development >> dev.bat
echo python main.py >> dev.bat
echo pause >> dev.bat
echo.

echo ============================================================
echo                  INSTALLATION COMPLETED!
echo ============================================================
echo.
echo Next steps:
echo 1. Edit .env file with your API keys and settings
echo 2. Run: start.bat (for normal startup)
echo 3. Or run: dev.bat (for development mode)
echo 4. Or manually: venv\Scripts\activate && python main.py
echo.
echo Default admin credentials:
echo   Username: admin
echo   Password: admin123
echo.
echo IMPORTANT: Change the admin password after first login!
echo.
echo For detailed instructions, see: INSTALLATION_GUIDE.md
echo.
pause
