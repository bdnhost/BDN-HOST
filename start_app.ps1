# Load environment variables from .env file
Write-Host "Loading environment variables from .env file..." -ForegroundColor Green
Get-Content ".env" | Where-Object { $_ -match "^\s*[^#]" } | ForEach-Object {
    $line = $_.Trim()
    if ($line -match "^([^=]+)=(.*)$") {
        $name = $matches[1].Trim()
        $value = $matches[2].Trim()
        
        # Remove quotes if present
        if ($value -match '^"(.*)"$') {
            $value = $matches[1]
        }
        elseif ($value -match "^'(.*)'$") {
            $value = $matches[1]
        }
        
        # Set the environment variable
        [System.Environment]::SetEnvironmentVariable($name, $value, "Process")
        Write-Host "  Set $name" -ForegroundColor DarkGray
    }
}

Write-Host "Environment variables loaded successfully!" -ForegroundColor Green

# Ensure instance directory exists
if (!(Test-Path "instance")) {
    New-Item -ItemType Directory -Path "instance" -Force
    Write-Host "Created instance directory" -ForegroundColor Green
}

# Ensure logs directory exists
if (!(Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" -Force
    Write-Host "Created logs directory" -ForegroundColor Green
}

# Start the application
Write-Host ""
Write-Host "Starting BDN-HOST SMS Dashboard..." -ForegroundColor Green
Write-Host "Visit: http://localhost:5000" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

python main.py
