#!/bin/bash
# Script to start the SMS4FREE to Google Sheets importer
# This script can be run manually or added to crontab

# Go to the project directory
cd "$(dirname "$0")"

# Create logs directory if it doesn't exist
mkdir -p logs

# Set path to log file
LOG_FILE="logs/sms4free_importer.log"

# Function to log messages
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Check if the process is already running
if pgrep -f "python sms4free_to_sheets.py" > /dev/null; then
    log "The SMS4FREE importer is already running. Skipping this run."
    exit 0
fi

# Log start
log "Starting SMS4FREE to Google Sheets importer..."

# Run the importer
python sms4free_to_sheets.py >> "$LOG_FILE" 2>&1

# Log result
if [ $? -eq 0 ]; then
    log "SMS4FREE importer completed successfully."
else
    log "ERROR: SMS4FREE importer failed."
fi