# Script to load environment variables from .env file and run the app
# This script is needed because PowerShell doesn't automatically load .env files

# Check if .env file exists
if (!(Test-Path ".env")) {
    Write-Host "Error: .env file not found!" -ForegroundColor Red
    Write-Host "Please make sure you have created the .env file first." -ForegroundColor Yellow
    exit 1
}

# Read and load environment variables from .env file
Write-Host "Loading environment variables from .env file..." -ForegroundColor Green
Get-Content ".env" | Where-Object { $_ -match "^\s*[^#]" } | ForEach-Object {
    $line = $_.Trim()
    if ($line -match "^([^=]+)=(.*)$") {
        $name = $matches[1]
        $value = $matches[2]
        
        # Remove quotes if present
        if ($value -match '^"(.*)"$') {
            $value = $matches[1]
        }
        elseif ($value -match "^'(.*)'$") {
            $value = $matches[1]
        }
        
        # Set the environment variable
        Set-Variable -Name $name -Value $value -Scope Global -ErrorAction SilentlyContinue
        [System.Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

Write-Host "Environment variables loaded successfully!" -ForegroundColor Green

# Check if SESSION_SECRET is set (critical for app.py)
if ([System.Environment]::GetEnvironmentVariable("SESSION_SECRET") -eq $null) {
    Write-Host "WARNING: SESSION_SECRET not found in .env file!" -ForegroundColor Yellow
    Write-Host "Please make sure your .env file contains: SESSION_SECRET=your-secret-key" -ForegroundColor Yellow
}

# Create necessary directories
if (!(Test-Path "instance")) {
    New-Item -ItemType Directory -Path "instance" -Force
    Write-Host "Created instance directory" -ForegroundColor Green
}

if (!(Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" -Force
    Write-Host "Created logs directory" -ForegroundColor Green
}

# Initialize database
Write-Host "Initializing database..." -ForegroundColor Green
python -c "from app import app; from models import db; app.app_context().push(); db.create_all(); print('Database initialized successfully')"

# Create admin user if it doesn't exist
Write-Host "Creating default admin user..." -ForegroundColor Green
python -c "from app import app; from models import User, db; app.app_context().push(); 
admin = User.query.filter_by(username='admin').first(); 
if not admin: 
    admin = User(username='admin', email='admin@localhost', is_admin=True); 
    admin.set_password('admin123'); 
    db.session.add(admin); 
    db.session.commit(); 
    print('Admin user created: admin/admin123')
else: 
    print('Admin user already exists')"

# Start the application
Write-Host "Starting BDN-HOST SMS Dashboard..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

python main.py
